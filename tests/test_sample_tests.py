"""Offline tests for sample synchronization and metric comparison."""

from scripts.run_sample_tests import metrics_match
from scripts.sync_site_samples import SAMPLE_FILES, sync_samples


def test_metrics_match_ignores_timing_and_paths():
    actual = {"metrics": {"mota": 0.9667, "runtime_ms": 12.3}, "output": "tmp/a.png"}
    expected = {"metrics": {"mota": 0.9667, "runtime_ms": 99.9}, "output": "docs/a.png"}
    assert metrics_match(actual, expected)
    assert not metrics_match(actual, {"metrics": {"mota": 0.5}})
    assert not metrics_match(
        {"pairs": [{"id": 1}, {"id": 2}]}, {"pairs": [{"id": 1}]}
    )


def test_site_samples_are_synced_with_committed_evidence():
    copied = sync_samples()
    assert len(copied) >= len(SAMPLE_FILES)
    copied_names = {path.name for path in copied}
    assert set(SAMPLE_FILES).issubset(copied_names)
    assert all(path.is_file() and path.stat().st_size > 0 for path in copied)
    # Real public-dataset samples (small OpenCV BSD files) should also sync.
    assert "SOURCES.md" in copied_names
