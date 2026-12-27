"""Offline tests for the Project 01 reproducible evaluation scripts."""

import json

import cv2
import numpy as np
from scripts.evaluate_enhancement import (
    FLAT_ROI,
    chroma_mean_abs_delta,
    enhancement_variants,
    luminance_histogram,
    measure,
    run_evaluation,
    sweep_clahe,
)
from scripts.generate_low_light_sample import FLAT_ROI as GENERATOR_ROI
from scripts.generate_low_light_sample import SEED, build_low_light_image


def test_synthetic_fixture_is_deterministic_and_roi_aligned():
    assert FLAT_ROI == GENERATOR_ROI
    first = build_low_light_image(seed=SEED)
    second = build_low_light_image(seed=SEED)
    other = build_low_light_image(seed=SEED + 1)
    assert first.dtype == np.uint8
    assert first.shape == (240, 320, 3)
    assert np.array_equal(first, second)
    assert not np.array_equal(first, other)


def test_metrics_show_noise_amplification_and_color_preservation():
    source = build_low_light_image(seed=SEED)
    variants = enhancement_variants(source, clip_limit=2.0, tile_grid=(8, 8))
    original = measure(variants["original"])
    global_he = measure(variants["global"])
    clahe = measure(variants["clahe"])
    assert original["flat_roi_noise_std"] < clahe["flat_roi_noise_std"]
    assert clahe["flat_roi_noise_std"] < global_he["flat_roi_noise_std"]
    assert global_he["dynamic_range_p95_p05"] > clahe["dynamic_range_p95_p05"]
    assert chroma_mean_abs_delta(source, variants["original"]) == 0.0
    assert chroma_mean_abs_delta(source, variants["clahe"]) < 0.5
    assert len(luminance_histogram(source)) == 256
    assert int(luminance_histogram(source).sum()) == source.shape[0] * source.shape[1]


def test_clahe_sweep_records_clip_limit_tradeoff():
    source = build_low_light_image(seed=SEED)
    rows = sweep_clahe(
        source, clip_limits=(1.0, 4.0), tile_grids=((4, 4), (16, 16))
    )
    assert len(rows) == 4
    low = rows[0]  # clip_limit=1.0, tile_grid=(4, 4)
    high = rows[2]  # clip_limit=4.0, tile_grid=(4, 4)
    assert high["flat_roi_noise_std"] > low["flat_roi_noise_std"]
    assert high["dynamic_range_p95_p05"] > low["dynamic_range_p95_p05"]


def test_run_evaluation_writes_reproducible_assets(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    source_path = tmp_path / "input.png"
    cv2.imwrite(str(source_path), build_low_light_image(seed=SEED))
    folder = tmp_path / "assets"
    first = run_evaluation(source_path, folder, repetitions=1, sweep=False)
    assert (folder / "low-light-global.png").is_file()
    assert (folder / "low-light-clahe.png").is_file()
    assert (folder / "low-light-histograms.svg").is_file()
    report = json.loads((folder / "low-light-evaluation.json").read_text())
    assert report == first
    assert first["synthetic_fixture"] is True
    assert set(first["methods"]) == {"original", "global", "clahe"}
    original_bytes = (folder / "low-light-clahe.png").read_bytes()
    run_evaluation(source_path, folder, repetitions=1, sweep=False)
    assert (folder / "low-light-clahe.png").read_bytes() == original_bytes
    svg = (folder / "low-light-histograms.svg").read_text()
    assert "<polyline" in svg and "#ea580c" in svg and "#15803d" in svg
