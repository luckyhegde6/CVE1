"""Tests for bounded orchestration and circuit recovery."""

from concurrent.futures import CancelledError
from threading import Event

import pytest

from cve1.orchestration import (
    CircuitOpenError,
    HarnessClosedError,
    OrchestrationHarness,
    OverloadedError,
    RetryPolicy,
    TaskContext,
)


def test_safe_callback_retries_and_records_context():
    attempts = 0
    context = TaskContext(task_id="task-1", parent_task_id="parent-1")
    with OrchestrationHarness(
        retry_policy=RetryPolicy(max_attempts=2, initial_delay=0, max_delay=0),
        sleeper=lambda _: None,
    ) as harness:
        def operation() -> str:
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise TimeoutError("transient")
            return "done"

        assert harness.run(
            "sample-api", operation, retry_safe=True, context=context
        ) == "done"
        health = harness.health()

    assert attempts == 2
    assert health.retries == 1
    assert health.succeeded == 1
    assert health.circuits["sample-api"] == "closed"
    assert any(
        event.name == "retry"
        and event.task_id == "task-1"
        and event.parent_task_id == "parent-1"
        for event in health.recent_events
    )


def test_non_idempotent_operation_is_never_retried():
    attempts = 0
    with OrchestrationHarness(
        retry_policy=RetryPolicy(max_attempts=4, initial_delay=0, max_delay=0)
    ) as harness:
        def operation() -> None:
            nonlocal attempts
            attempts += 1
            raise TimeoutError("ambiguous result")

        with pytest.raises(TimeoutError, match="ambiguous"):
            harness.run("generation", operation)
        health = harness.health()

    assert attempts == 1
    assert health.retries == 0
    assert health.failed == 1
    assert health.circuits.get("generation", "closed") == "closed"


def test_queue_is_bounded_and_saturation_is_reported():
    started = Event()
    release = Event()
    harness = OrchestrationHarness(max_workers=1, queue_capacity=1)
    first = harness.submit("workflow", lambda: (started.set(), release.wait(2)))
    assert started.wait(2)
    second = harness.submit("workflow", lambda: "queued")

    with pytest.raises(OverloadedError):
        harness.submit("workflow", lambda: "must not run")
    assert harness.health().rejected == 1

    release.set()
    first.result(timeout=2)
    assert second.result(timeout=2) == "queued"
    harness.shutdown()


def test_circuit_opens_then_allows_one_successful_recovery_probe():
    now = [10.0]
    with OrchestrationHarness(
        max_workers=1,
        queue_capacity=1,
        circuit_failure_threshold=2,
        circuit_cooldown=5,
        retry_policy=RetryPolicy(max_attempts=1),
        clock=lambda: now[0],
    ) as harness:
        for _ in range(2):
            with pytest.raises(ConnectionError):
                harness.run("remote", lambda: (_ for _ in ()).throw(ConnectionError()))
        assert harness.health().circuits["remote"] == "open"
        with pytest.raises(CircuitOpenError):
            harness.run("remote", lambda: "blocked")

        now[0] += 5
        assert harness.run("remote", lambda: "recovered") == "recovered"
        health = harness.health()

    assert health.circuits["remote"] == "closed"
    assert any(event.name == "circuit_half_open" for event in health.recent_events)
    assert any(event.name == "circuit_closed" for event in health.recent_events)


def test_permanent_failure_does_not_trip_service_circuit():
    with OrchestrationHarness(circuit_failure_threshold=1) as harness:
        with pytest.raises(ValueError):
            harness.run(
                "remote", lambda: (_ for _ in ()).throw(ValueError("bad input"))
            )
        assert harness.health().circuits["remote"] == "closed"


def test_context_events_do_not_capture_callback_payload():
    secret_prompt = "private prompt should never enter events"
    context = TaskContext(task_id="safe-id")
    with OrchestrationHarness() as harness:
        harness.run("vision", lambda: secret_prompt, context=context)
        events = harness.health().recent_events

    assert all(not hasattr(event, "payload") for event in events)
    assert all(secret_prompt not in repr(event) for event in events)


def test_shutdown_rejects_new_work():
    harness = OrchestrationHarness()
    harness.shutdown()

    with pytest.raises(HarnessClosedError):
        harness.submit("closed", lambda: None)


def test_retry_policy_rejects_invalid_budgets():
    with pytest.raises(ValueError, match="max_attempts"):
        RetryPolicy(max_attempts=0)
    with pytest.raises(ValueError, match="max_delay"):
        RetryPolicy(initial_delay=2, max_delay=1)


def test_cancelled_pending_task_releases_queue_slot():
    started = Event()
    release = Event()
    harness = OrchestrationHarness(max_workers=1, queue_capacity=1)
    running = harness.submit("worker", lambda: (started.set(), release.wait(2)))
    assert started.wait(2)
    queued = harness.submit("worker", lambda: "cancel")
    harness.shutdown(wait=False, cancel_futures=True)
    with pytest.raises(CancelledError):
        queued.result(timeout=2)
    release.set()
    running.result(timeout=2)
    assert harness.health().queued == 0


def test_failed_half_open_probe_reopens_circuit():
    now = [100.0]
    with OrchestrationHarness(
        circuit_failure_threshold=1, circuit_cooldown=10.0, clock=lambda: now[0]
    ) as harness:
        with pytest.raises(ConnectionError):
            harness.run("remote", lambda: (_ for _ in ()).throw(ConnectionError()))
        assert harness.health().circuits["remote"] == "open"
        now[0] += 11
        with pytest.raises(ValueError):
            harness.run("remote", lambda: (_ for _ in ()).throw(ValueError()))
        assert harness.health().circuits["remote"] == "open"
        with pytest.raises(CircuitOpenError):
            harness.run("remote", lambda: "blocked")


def test_retry_stops_when_circuit_opens():
    with OrchestrationHarness(
        max_workers=1, circuit_failure_threshold=1, sleeper=lambda _: None
    ) as harness:
        with pytest.raises(ConnectionError):
            harness.run(
                "remote",
                lambda: (_ for _ in ()).throw(ConnectionError()),
                retry_safe=True,
            )
        health = harness.health()
        assert health.circuits["remote"] == "open"
        assert health.retries == 0
        assert health.failed == 1


def test_in_worker_identifies_active_callback_thread():
    with OrchestrationHarness() as harness:
        assert harness.in_worker() is False
        assert harness.run("local", harness.in_worker) is True
        assert harness.in_worker() is False
