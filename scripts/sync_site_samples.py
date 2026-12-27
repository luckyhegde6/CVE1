"""Copy committed project sample assets into the published site directory."""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "assets" / "samples"
DESTINATION = ROOT / "site" / "assets" / "samples"

SAMPLE_FILES = (
    "low-light-synthetic.png",
    "low-light-global.png",
    "low-light-clahe.png",
    "low-light-histograms.svg",
    "low-light-evaluation.json",
    "part-inspection-input.png",
    "part-inspection-annotated.png",
    "part-inspection-evaluation.json",
    "checkerboard-view.png",
    "checkerboard-undistorted.png",
    "document-perspective.png",
    "document-rectified.png",
    "calibration-evaluation.json",
    "motion-frame.png",
    "motion-vector-overlay.png",
    "motion-evaluation.json",
    "stereo-left.png",
    "stereo-right.png",
    "stereo-depth.png",
    "stereo-evaluation.json",
    "tracking-overlay.png",
    "tracking-evaluation.json",
    "vo-map.png",
    "vo-evaluation.json",
)


def sync_samples() -> list[Path]:
    """Copy sample files and return destination paths."""
    DESTINATION.mkdir(parents=True, exist_ok=True)
    copied: list[Path] = []
    for name in SAMPLE_FILES:
        source = SOURCE / name
        if not source.is_file():
            raise FileNotFoundError(f"Missing committed sample: {source}")
        target = DESTINATION / name
        shutil.copyfile(source, target)
        if target.stat().st_size != source.stat().st_size:
            raise OSError(f"Sample copy size mismatch: {target}")
        copied.append(target)
    # Small real public-dataset samples (OpenCV BSD) with provenance in real/SOURCES.md
    real_src = SOURCE / "real"
    real_dst = DESTINATION / "real"
    if real_src.is_dir():
        real_dst.mkdir(parents=True, exist_ok=True)
        for source in sorted(real_src.iterdir()):
            if not source.is_file():
                continue
            target = real_dst / source.name
            shutil.copyfile(source, target)
            copied.append(target)
    return copied


def main() -> int:
    """Synchronize site samples and report sizes."""
    copied = sync_samples()
    total = sum(path.stat().st_size for path in copied)
    print(f"Synced {len(copied)} sample files to {DESTINATION} ({total} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
