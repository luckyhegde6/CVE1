"""Offline tests for the Project 02 evidence script and inspection CLI."""

import json

import cv2
from scripts.evaluate_inspection import build_inspection_scene, run_evaluation

from cve1.cli import main


def test_inspection_scene_is_deterministic():
    first, parts = build_inspection_scene(seed=42)
    second, _ = build_inspection_scene(seed=42)
    assert first.shape == (240, 360, 3)
    assert len(parts) == 5
    assert cv2.imencode(".png", first)[1].tobytes() == cv2.imencode(
        ".png", second
    )[1].tobytes()


def test_run_evaluation_writes_measured_evidence(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    report = run_evaluation(tmp_path / "evidence")
    assert report["metrics"]["count"] == 4
    assert report["metrics"]["expected_count"] == 4
    assert report["metrics"]["count_accuracy"] == 1.0
    assert report["metrics"]["precision"] == 1.0
    assert report["metrics"]["recall"] == 1.0
    assert [part["shape"] for part in report["detected_parts"]] == [
        "circle",
        "square",
        "rectangle",
        "circle",
    ]
    saved = json.loads(
        (tmp_path / "evidence" / "part-inspection-evaluation.json").read_text()
    )
    assert saved == report
    assert (tmp_path / "evidence" / "part-inspection-input.png").is_file()
    assert (tmp_path / "evidence" / "part-inspection-annotated.png").is_file()


def test_inspect_cli_writes_annotated_image(tmp_path, capsys):
    scene, _ = build_inspection_scene()
    source = tmp_path / "scene.png"
    cv2.imwrite(str(source), scene)
    destination = tmp_path / "annotated.png"
    code = main(
        [
            "inspect",
            str(source),
            "--output",
            str(destination),
            "--min-area",
            "100",
            "--exclude-border",
        ]
    )
    assert code == 0
    assert destination.is_file()
    assert "Detected 4 parts" in capsys.readouterr().out
