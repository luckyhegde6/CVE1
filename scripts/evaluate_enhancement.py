"""Reproducible before/after evaluation for Project 01 enhancement methods.

Writes derived images, a luminance-histogram SVG, and a JSON measurement record.
Metrics describe the tested fixture only; they are not perceptual-quality scores.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from cve1.enhancement import enhance_luminance
from cve1.image_io import load_image

# Flat dark patch in scripts/generate_low_light_sample.py, used for noise measurement.
FLAT_ROI = (15, 15, 65, 65)

METHODS = ("original", "global", "clahe")
HISTOGRAM_WIDTH = 720
HISTOGRAM_HEIGHT = 260
SERIES_COLORS = {
    "original": "#475569",
    "global": "#ea580c",
    "clahe": "#15803d",
}


def luminance(image: np.ndarray) -> np.ndarray:
    """Return the 8-bit luminance (LAB L) plane of a grayscale or BGR image."""
    if image.ndim == 2:
        return image
    if image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("Expected a grayscale or 3-channel BGR image.")
    return cv2.cvtColor(image, cv2.COLOR_BGR2LAB)[:, :, 0]


def luminance_histogram(image: np.ndarray) -> np.ndarray:
    """Return the 256-bin luminance histogram of an image."""
    return np.bincount(luminance(image).ravel(), minlength=256)


def measure(image: np.ndarray) -> dict[str, float | int]:
    """Compute descriptive luminance, clipping, and flat-region noise metrics."""
    plane = luminance(image)
    histogram = np.bincount(plane.ravel(), minlength=256)
    percentiles = np.percentile(plane, [5, 50, 95])
    x0, y0, x1, y1 = FLAT_ROI
    flat = plane[y0:y1, x0:x1].astype(np.float64)
    clipped = int(np.count_nonzero((plane == 0) | (plane == 255)))
    return {
        "luminance_mean": round(float(plane.mean()), 3),
        "p05": round(float(percentiles[0]), 2),
        "p50": round(float(percentiles[1]), 2),
        "p95": round(float(percentiles[2]), 2),
        "dynamic_range_p95_p05": round(float(percentiles[2] - percentiles[0]), 2),
        "occupied_bins": int(np.count_nonzero(histogram)),
        "clipped_pixels_pct": round(100.0 * clipped / plane.size, 3),
        "flat_roi_noise_std": round(float(flat.std()), 3),
    }


def chroma_mean_abs_delta(original: np.ndarray, enhanced: np.ndarray) -> float:
    """Return mean absolute A/B chroma difference in CIE LAB units."""
    if original.ndim != 3 or enhanced.ndim != 3:
        return 0.0
    original_lab = cv2.cvtColor(original, cv2.COLOR_BGR2LAB)[:, :, 1:].astype(
        np.float64
    )
    enhanced_lab = cv2.cvtColor(enhanced, cv2.COLOR_BGR2LAB)[:, :, 1:].astype(
        np.float64
    )
    return round(float(np.abs(enhanced_lab - original_lab).mean()), 3)


def render_histogram_svg(
    histograms: dict[str, np.ndarray], *, title: str = "Luminance histograms"
) -> str:
    """Render normalized 256-bin luminance histograms as a compact SVG."""
    left, top, plot_width, plot_height = 56, 34, 620, 180
    max_count = max(int(hist.max()) for hist in histograms.values()) or 1
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '
        f'{HISTOGRAM_WIDTH} {HISTOGRAM_HEIGHT}" role="img" '
        'aria-labelledby="title">',
        f'<title id="title">{title}</title>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{left}" y="22" font-family="sans-serif" font-size="14" '
        f'font-weight="700" fill="#0f172a">{title}</text>',
        f'<rect x="{left}" y="{top}" width="{plot_width}" height="{plot_height}" '
        'fill="#f8fafc" stroke="#334155" stroke-width="1"/>',
    ]
    for tick in (0, 64, 128, 192, 255):
        x = left + plot_width * tick / 255
        lines.append(
            f'<line x1="{x:.1f}" y1="{top + plot_height}" x2="{x:.1f}" '
            f'y2="{top + plot_height + 5}" stroke="#334155"/>'
        )
        lines.append(
            f'<text x="{x:.1f}" y="{top + plot_height + 19}" '
            'text-anchor="middle" font-family="sans-serif" font-size="10" '
            f'fill="#475569">{tick}</text>'
        )
    lines.append(
        f'<text x="{left + plot_width / 2:.1f}" y="{HISTOGRAM_HEIGHT - 8}" '
        'text-anchor="middle" font-family="sans-serif" font-size="11" '
        'fill="#334155">LAB L intensity (0–255)</text>'
    )
    for name, hist in histograms.items():
        points = []
        for intensity, count in enumerate(hist):
            x = left + plot_width * intensity / 255
            y = top + plot_height * (1 - count / max_count)
            points.append(f"{x:.1f},{y:.1f}")
        lines.append(
            f'<polyline fill="none" stroke="{SERIES_COLORS[name]}" '
            f'stroke-width="2" points="{" ".join(points)}"/>'
        )
    legend_x = left + 8
    for name in histograms:
        lines.append(
            f'<rect x="{legend_x}" y="{top + 8}" width="10" height="10" '
            f'fill="{SERIES_COLORS[name]}"/>'
        )
        lines.append(
            f'<text x="{legend_x + 14}" y="{top + 17}" '
            'font-family="sans-serif" font-size="11" '
            f'fill="#0f172a">{name}</text>'
        )
        legend_x += 92
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


def enhancement_variants(
    image: np.ndarray, *, clip_limit: float, tile_grid: tuple[int, int]
) -> dict[str, np.ndarray]:
    """Build original, global-equalized, and CLAHE-enhanced images."""
    return {
        "original": image,
        "global": enhance_luminance(image, method="global"),
        "clahe": enhance_luminance(
            image, method="clahe", clip_limit=clip_limit, tile_grid_size=tile_grid
        ),
    }


def run_evaluation(
    input_path: str | Path,
    output_dir: str | Path,
    *,
    clip_limit: float = 2.0,
    tile_grid: tuple[int, int] = (8, 8),
    repetitions: int = 3,
    sweep: bool = True,
) -> dict[str, Any]:
    """Run, save, and measure the three enhancement variants."""
    if repetitions < 1:
        raise ValueError("repetitions must be at least one.")
    source = load_image(Path(input_path))
    folder = Path(output_dir).expanduser().resolve()
    folder.mkdir(parents=True, exist_ok=True)
    variants = enhancement_variants(
        source, clip_limit=clip_limit, tile_grid=tile_grid
    )
    results: dict[str, Any] = {}
    histograms: dict[str, np.ndarray] = {}
    operations = {
        "original": lambda: source.copy(),
        "global": lambda: enhance_luminance(source, method="global"),
        "clahe": lambda: enhance_luminance(
            source,
            method="clahe",
            clip_limit=clip_limit,
            tile_grid_size=tile_grid,
        ),
    }
    for name, image in variants.items():
        if name == "original":
            target = Path(input_path)
        else:
            target = folder / f"low-light-{name}.png"
            written = cv2.imwrite(str(target), image)
            if not (written[0] if isinstance(written, tuple) else written):
                raise OSError(f"Could not write enhanced image: {target}")
        started = time.perf_counter()
        for _ in range(repetitions):
            operations[name]()
        elapsed_ms = (time.perf_counter() - started) * 1000 / repetitions
        metrics = measure(image)
        metrics["chroma_mean_abs_delta"] = chroma_mean_abs_delta(source, image)
        metrics["median_runtime_ms"] = round(elapsed_ms, 3)
        metrics["output_path"] = _display_path(target)
        results[name] = metrics
        histograms[name] = luminance_histogram(image)
    base_noise = results["original"]["flat_roi_noise_std"]
    for name in METHODS:
        results[name]["flat_noise_ratio_vs_original"] = round(
            float(results[name]["flat_roi_noise_std"]) / base_noise, 3
        )
    svg_path = folder / "low-light-histograms.svg"
    svg_path.write_text(
        render_histogram_svg(histograms), encoding="utf-8"
    )
    report = {
        "input": str(Path(input_path)),
        "synthetic_fixture": True,
        "seed": 20261226,
        "parameters": {
            "clip_limit": clip_limit,
            "tile_grid": list(tile_grid),
            "repetitions": repetitions,
        },
        "methods": results,
        "clahe_sweep": sweep_clahe(source) if sweep else [],
        "histogram_svg": _display_path(svg_path),
        "note": (
            "Descriptive metrics on a self-authored synthetic fixture; not "
            "perceptual quality scores or claims about real photographs."
        ),
    }
    (folder / "low-light-evaluation.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return report


def sweep_clahe(
    image: np.ndarray,
    *,
    clip_limits: tuple[float, ...] = (1.0, 2.0, 4.0),
    tile_grids: tuple[tuple[int, int], ...] = ((4, 4), (8, 8), (16, 16)),
) -> list[dict[str, Any]]:
    """Measure how CLAHE clip limit and tile grid affect range and flat noise."""
    rows: list[dict[str, Any]] = []
    for clip_limit in clip_limits:
        for tile_grid in tile_grids:
            enhanced = enhance_luminance(
                image,
                method="clahe",
                clip_limit=clip_limit,
                tile_grid_size=tile_grid,
            )
            metrics = measure(enhanced)
            rows.append(
                {
                    "clip_limit": clip_limit,
                    "tile_grid": list(tile_grid),
                    "dynamic_range_p95_p05": metrics["dynamic_range_p95_p05"],
                    "flat_roi_noise_std": metrics["flat_roi_noise_std"],
                    "clipped_pixels_pct": metrics["clipped_pixels_pct"],
                    "chroma_mean_abs_delta": chroma_mean_abs_delta(image, enhanced),
                }
            )
    return rows


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(Path.cwd()))
    except ValueError:
        return str(path)


def main() -> int:
    """Run the documented Project 01 evaluation protocol."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("docs/assets/samples/low-light-synthetic.png"),
    )
    parser.add_argument(
        "--output-dir", type=Path, default=Path("docs/assets/samples")
    )
    parser.add_argument("--clip-limit", type=float, default=2.0)
    parser.add_argument("--tile-grid", type=int, nargs=2, default=(8, 8))
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--no-sweep", action="store_true")
    args = parser.parse_args()
    report = run_evaluation(
        args.input,
        args.output_dir,
        clip_limit=args.clip_limit,
        tile_grid=tuple(args.tile_grid),
        repetitions=args.repetitions,
        sweep=not args.no_sweep,
    )
    for name in METHODS:
        metrics = report["methods"][name]
        print(
            f"{name}: mean={metrics['luminance_mean']} "
            f"range={metrics['dynamic_range_p95_p05']} "
            f"noise_std={metrics['flat_roi_noise_std']} "
            f"clipped={metrics['clipped_pixels_pct']}% "
            f"runtime={metrics['median_runtime_ms']}ms"
        )
    print(f"Wrote {report['histogram_svg']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
