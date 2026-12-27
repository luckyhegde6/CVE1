"""Run every project sample script and record reproducible results."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "docs" / "assets" / "samples"
IGNORE_KEYS = {
    "runtime_ms",
    "processing_ms",
    "median_runtime_ms",
    "processing_fps",
    "estimated_fps",
    "median_processing_ms",
    "mean_processing_ms",
    "mean_estimated_fps",
    "input",
    "output",
    "output_path",
    "annotated",
    "overlay",
    "map",
    "histogram_svg",
}

EVALUATIONS = (
    (
        "01-enhancement",
        "scripts/evaluate_enhancement.py",
        "low-light-evaluation.json",
    ),
    (
        "02-inspection",
        "scripts/evaluate_inspection.py",
        "part-inspection-evaluation.json",
    ),
    (
        "03-calibration",
        "scripts/evaluate_calibration.py",
        "calibration-evaluation.json",
    ),
    ("04-motion", "scripts/evaluate_motion.py", "motion-evaluation.json"),
    ("05-stereo", "scripts/evaluate_stereo.py", "stereo-evaluation.json"),
    ("09-tracking", "scripts/evaluate_tracking.py", "tracking-evaluation.json"),
    ("10-vo", "scripts/evaluate_vo.py", "vo-evaluation.json"),
)

CLI_SAMPLES = (
    (
        "CLI-info",
        [
            "-m",
            "cve1.cli",
            "info",
            "docs/assets/samples/low-light-synthetic.png",
        ],
    ),
    (
        "CLI-gray",
        [
            "-m",
            "cve1.cli",
            "gray",
            "docs/assets/samples/low-light-synthetic.png",
            "--output",
            "outputs/sample-tests/cli-gray.png",
        ],
    ),
    (
        "CLI-inspect",
        [
            "-m",
            "cve1.cli",
            "inspect",
            "docs/assets/samples/part-inspection-input.png",
            "--output",
            "outputs/sample-tests/cli-inspect.png",
            "--exclude-border",
        ],
    ),
)


def _strip_volatile(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: _strip_volatile(item)
            for key, item in value.items()
            if key not in IGNORE_KEYS
        }
    if isinstance(value, list):
        return [_strip_volatile(item) for item in value]
    return value


def metrics_match(actual: Any, expected: Any, *, tolerance: float = 1e-3) -> bool:
    """Compare deterministic measured metrics, ignoring timing and paths."""
    left, right = _strip_volatile(actual), _strip_volatile(expected)
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(
            metrics_match(left[key], right[key], tolerance=tolerance) for key in left
        )
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            metrics_match(a, b, tolerance=tolerance)
            for a, b in zip(left, right, strict=True)
        )
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return abs(float(left) - float(right)) <= tolerance
    return left == right


def _run(argv: list[str]) -> dict[str, Any]:
    started = time.perf_counter()
    completed = subprocess.run(
        [sys.executable, *argv],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    return {
        "argv": argv,
        "exit_code": completed.returncode,
        "stdout": completed.stdout.strip()[-1000:],
        "stderr": completed.stderr.strip()[-1000:],
        "duration_ms": round((time.perf_counter() - started) * 1000, 2),
    }


def run_all(*, output_dir: str | Path = "outputs/sample-tests") -> dict[str, Any]:
    """Run all sample scripts/CLI examples and write a JSON record."""
    folder = (ROOT / output_dir).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, Any]] = []

    generated = _run(
        [
            "scripts/generate_low_light_sample.py",
            "--output",
            str(folder / "low-light-synthetic.png"),
        ]
    )
    generated["id"] = "P01-generate-fixture"
    results.append(generated)

    for name, script, report_name in EVALUATIONS:
        target = folder / name
        entry = _run([script, "--output-dir", str(target)])
        entry["id"] = name
        produced = target / report_name
        reference = REFERENCE / report_name
        if entry["exit_code"] == 0 and produced.is_file() and reference.is_file():
            actual = json.loads(produced.read_text(encoding="utf-8"))
            expected = json.loads(reference.read_text(encoding="utf-8"))
            entry["metrics_match_reference"] = metrics_match(actual, expected)
        else:
            entry["metrics_match_reference"] = False
        results.append(entry)

    for name, argv in CLI_SAMPLES:
        entry = _run(argv)
        entry["id"] = name
        results.append(entry)

    passed = sum(
        1
        for item in results
        if item["exit_code"] == 0 and item.get("metrics_match_reference", True)
    )
    report = {
        "suite": "CVE1 project sample tests",
        "passed": passed,
        "total": len(results),
        "status": "ok" if passed == len(results) else "failed",
        "results": results,
        "note": (
            "Deterministic metric values compared to committed evidence; "
            "timings and output paths are recorded but excluded from matching."
        ),
    }
    for path in (
        REFERENCE / "sample-test-run.json",
        ROOT / "site" / "assets" / "samples" / "sample-test-run.json",
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> int:
    """Run the sample suite and print its status."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="outputs/sample-tests")
    args = parser.parse_args()
    report = run_all(output_dir=args.output_dir)
    for item in report["results"]:
        match = item.get("metrics_match_reference", "n/a")
        print(f"{item['id']}: exit={item['exit_code']} metrics_match={match}")
    print(f"sample_tests: {report['passed']}/{report['total']} {report['status']}")
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
