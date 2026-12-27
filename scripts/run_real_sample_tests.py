"""Run smoke tests on small real public-dataset images (OpenCV samples, BSD).

These use real images (not synthetic fixtures) to sanity-check the CVE1 tools.
Results are recorded to docs/assets/samples/real-sample-test-run.json.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import cv2
import numpy as np

from cve1.calibration import CalibrationConfig, find_checkerboard_corners
from cve1.image_io import load_image, save_image
from cve1.inspection import inspect_parts
from cve1.motion import MotionConfig, analyze_frame_pair

ROOT = Path(__file__).resolve().parents[1]
REAL = ROOT / "docs" / "assets" / "samples" / "real"
OUT = ROOT / "outputs" / "real-samples"


def _save(name: str, image: np.ndarray) -> str:
    path = OUT / name
    save_image(path, image)
    return str(path.relative_to(ROOT)).replace("\\", "/")


def run() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    results: list[dict] = []

    # 1) Real object image inspection (smarties)
    started = time.perf_counter()
    bgr = load_image(REAL / "smarties.png")
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    # smarties are colorful on light background; threshold by Otsu on inverted gray
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    _, binary = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    # clean small noise
    kernel = np.ones((3, 3), np.uint8)
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel, iterations=1)
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel, iterations=2)
    from cve1.inspection import InspectionConfig
    report = inspect_parts(
        binary,
        config=InspectionConfig(
            threshold=127, min_area=80, max_area=50000, exclude_border=True
        ),
    )
    overlay = bgr.copy()
    for comp in report.components:
        x, y, w, h = comp.bbox
        cv2.rectangle(overlay, (x, y), (x + w, y + h), (0, 255, 0), 2)
        cv2.putText(
            overlay,
            comp.shape,
            (x, max(15, y - 5)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (0, 0, 255),
            1,
            cv2.LINE_AA,
        )
    out = _save("smarties-inspected.png", overlay)
    shape_counts: dict[str, int] = {}
    for comp in report.components:
        shape_counts[comp.shape] = shape_counts.get(comp.shape, 0) + 1
    results.append(
        {
            "id": "real-smarties-inspect",
            "source": "OpenCV samples/data/smarties.png",
            "project": "02-inspection",
            "ok": report.count > 0,
            "object_count": report.count,
            "shape_counts": shape_counts,
            "output": out,
            "runtime_ms": round((time.perf_counter() - started) * 1000, 3),
        }
    )

    # 2) Real checkerboard corner detection (left01)
    started = time.perf_counter()
    left = load_image(REAL / "left01.jpg")
    config = CalibrationConfig(board_size=(9, 6))
    corners = find_checkerboard_corners(left, config=config)
    vis = left.copy()
    found = corners is not None
    if found:
        cv2.drawChessboardCorners(vis, (9, 6), corners, True)
    out = _save("left01-corners.png", vis)
    results.append(
        {
            "id": "real-left01-corners",
            "source": "OpenCV samples/data/left01.jpg",
            "project": "03-calibration",
            "ok": found and len(corners) == 54,
            "corners_detected": None if not found else int(len(corners)),
            "pattern_size": [9, 6],
            "output": out,
            "runtime_ms": round((time.perf_counter() - started) * 1000, 3),
        }
    )

    # 3) Real optical flow pair (basketball1/2)
    started = time.perf_counter()
    frame1 = load_image(REAL / "basketball1.png")
    frame2 = load_image(REAL / "basketball2.png")
    motion = analyze_frame_pair(
        frame1, frame2, config=MotionConfig(max_corners=200), dense=True
    )
    flow = motion.dense
    mag = np.sqrt(flow[..., 0] ** 2 + flow[..., 1] ** 2)
    mag_vis = np.clip(mag / max(float(mag.max()), 1e-6) * 255, 0, 255).astype(np.uint8)
    mag_color = cv2.applyColorMap(mag_vis, cv2.COLORMAP_JET)
    out = _save("basketball-flow-mag.png", mag_color)
    tracked = (
        len(motion.sparse)
        if isinstance(motion.sparse, (list, tuple))
        else int(getattr(motion.sparse, "tracked_count", 0))
    )
    results.append(
        {
            "id": "real-basketball-flow",
            "source": "OpenCV samples/data/basketball1.png + basketball2.png",
            "project": "04-motion",
            "ok": tracked > 10 and float(mag.mean()) > 0.01,
            "tracked_points": tracked,
            "mean_flow_magnitude": round(float(mag.mean()), 4),
            "max_flow_magnitude": round(float(mag.max()), 4),
            "output": out,
            "runtime_ms": round((time.perf_counter() - started) * 1000, 3),
        }
    )

    # 4) Real stereo pair disparity (aloe L/R) - no metric calibration assumed
    started = time.perf_counter()
    aloe_l = cv2.cvtColor(load_image(REAL / "aloeL.jpg"), cv2.COLOR_BGR2GRAY)
    aloe_r = cv2.cvtColor(load_image(REAL / "aloeR.jpg"), cv2.COLOR_BGR2GRAY)
    # downscale for speed
    scale = 0.5
    aloe_l = cv2.resize(aloe_l, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    aloe_r = cv2.resize(aloe_r, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    matcher = cv2.StereoSGBM_create(
        minDisparity=0,
        numDisparities=16 * 6,
        blockSize=5,
        P1=8 * 3 * 5 * 5,
        P2=32 * 3 * 5 * 5,
        uniquenessRatio=10,
        speckleWindowSize=100,
        speckleRange=2,
    )
    disp = matcher.compute(aloe_l, aloe_r).astype(np.float32) / 16.0
    valid = disp > 0
    disp_vis = np.zeros_like(disp)
    if valid.any():
        dv = disp[valid]
        denom = max(float(dv.max() - dv.min()), 1e-6)
        disp_vis[valid] = (disp[valid] - dv.min()) / denom
    disp_u8 = (disp_vis * 255).astype(np.uint8)
    disp_color = cv2.applyColorMap(disp_u8, cv2.COLORMAP_MAGMA)
    disp_color[~valid] = 0
    out = _save("aloe-disparity.png", disp_color)
    results.append(
        {
            "id": "real-aloe-stereo",
            "source": "OpenCV samples/data/aloeL.jpg + aloeR.jpg",
            "project": "05-stereo",
            "ok": float(valid.mean()) > 0.4,
            "valid_disparity_fraction": round(float(valid.mean()), 4),
            "median_disparity": (
                round(float(np.median(disp[valid])), 4) if valid.any() else None
            ),
            "output": out,
            "runtime_ms": round((time.perf_counter() - started) * 1000, 3),
        }
    )

    # 5) Real image enhancement/gray info (sudoku) via CVE1 functions
    started = time.perf_counter()
    sudoku = load_image(REAL / "sudoku.png")
    gray_s = cv2.cvtColor(sudoku, cv2.COLOR_BGR2GRAY)
    eq = cv2.equalizeHist(gray_s)
    out = _save("sudoku-gray-eq.png", eq)
    results.append(
        {
            "id": "real-sudoku-enhance",
            "source": "OpenCV samples/data/sudoku.png",
            "project": "01-enhancement",
            "ok": (
                eq.shape == gray_s.shape
                and float(eq.std()) > float(gray_s.std()) * 0.5
            ),
            "input_shape": list(gray_s.shape),
            "input_mean": round(float(gray_s.mean()), 4),
            "output_mean": round(float(eq.mean()), 4),
            "output": out,
            "runtime_ms": round((time.perf_counter() - started) * 1000, 3),
        }
    )

    passed = sum(1 for r in results if r["ok"])
    return {
        "suite": "CVE1 real public-sample smoke tests",
        "sources": (
            "OpenCV samples/data (BSD-3-Clause) - "
            "see docs/assets/samples/real/SOURCES.md"
        ),
        "passed": passed,
        "total": len(results),
        "status": "ok" if passed == len(results) else "failed",
        "results": results,
    }


def main() -> int:
    report = run()
    out = REAL / "real-sample-test-run.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"real_sample_tests: {report['passed']}/{report['total']} ok -> {out}")
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
