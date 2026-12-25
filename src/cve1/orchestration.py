"""Bounded local task orchestration with observable recovery controls."""

from __future__ import annotations

import time
import urllib.error
import uuid
from collections import deque
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from math import isfinite
from threading import BoundedSemaphore, RLock, local
from typing import TypeVar

T = TypeVar("T")


class OrchestrationError(RuntimeError):
    """Base error for local orchestration failures."""


class OverloadedError(OrchestrationError):
    """Raised when bounded admission capacity is exhausted."""


class CircuitOpenError(OrchestrationError):
    """Raised when a service circuit is open or another probe is running."""


class HarnessClosedError(OrchestrationError):
    """Raised when new work is submitted after shutdown begins."""


@dataclass(frozen=True)
class TaskContext:
    """Non-sensitive task lineage for local health and event reporting."""

    task_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    parent_task_id: str | None = None


@dataclass(frozen=True)
class RetryPolicy:
    """Bounded exponential backoff policy for explicitly safe operations."""

    max_attempts: int = 3
    initial_delay: float = 0.25
    max_delay: float = 2.0

    def __post_init__(self) -> None:
        if (
            isinstance(self.max_attempts, bool)
            or not isinstance(self.max_attempts, int)
            or self.max_attempts < 1
        ):
            raise ValueError("max_attempts must be at least one.")
        if (
            not isfinite(self.initial_delay)
            or not isfinite(self.max_delay)
            or self.initial_delay < 0
            or self.max_delay < 0
        ):
            raise ValueError("retry delays cannot be negative.")
        if self.max_delay < self.initial_delay:
            raise ValueError("max_delay must be at least initial_delay.")

    def delay(self, failed_attempt: int) -> float:
        """Return the bounded delay following a failed attempt."""
        return min(self.max_delay, self.initial_delay * (2 ** (failed_attempt - 1)))


@dataclass(frozen=True)
class OrchestrationEvent:
    """One bounded lifecycle event; never includes task payloads."""

    timestamp: str
    name: str
    service: str
    task_id: str
    parent_task_id: str | None
    attempt: int
    queued: int
    running: int
    error_type: str | None = None


@dataclass(frozen=True)
class HealthSnapshot:
    """Read-only counters and per-service circuit states."""

    max_workers: int
    queue_capacity: int
    queued: int
    running: int
    accepted: int
    succeeded: int
    failed: int
    retries: int
    rejected: int
    circuits: dict[str, str]
    recent_events: tuple[OrchestrationEvent, ...]


@dataclass
class _Circuit:
    state: str = "closed"
    consecutive_failures: int = 0
    open_until: float = 0.0


def _default_retryable(error: Exception) -> bool:
    is_transport_error = isinstance(
        error, (TimeoutError, ConnectionError, urllib.error.URLError)
    )
    return is_transport_error or (
        bool(getattr(error, "retryable", False))
    )


class OrchestrationHarness:
    """Run callbacks with bounded admission, load shedding, and safe recovery.

    Callbacks are never retried unless ``retry_safe`` is true. Events and health
    snapshots contain only task lineage and status, not prompts or request data.
    """

    def __init__(
        self,
        *,
        max_workers: int = 4,
        queue_capacity: int = 16,
        admission_timeout: float = 0.0,
        retry_policy: RetryPolicy | None = None,
        circuit_failure_threshold: int = 3,
        circuit_cooldown: float = 10.0,
        event_capacity: int = 256,
        retry_if: Callable[[Exception], bool] | None = None,
        sleeper: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if (
            isinstance(max_workers, bool)
            or not isinstance(max_workers, int)
            or isinstance(queue_capacity, bool)
            or not isinstance(queue_capacity, int)
            or max_workers < 1
            or queue_capacity < 0
        ):
            raise ValueError(
                "max_workers must be positive and queue_capacity non-negative."
            )
        if (
            not isfinite(admission_timeout)
            or not isfinite(circuit_cooldown)
            or admission_timeout < 0
            or circuit_cooldown <= 0
        ):
            raise ValueError(
                "admission_timeout must be non-negative and cooldown positive."
            )
        if circuit_failure_threshold < 1 or event_capacity < 1:
            raise ValueError("circuit threshold and event capacity must be positive.")
        self.max_workers = max_workers
        self.queue_capacity = queue_capacity
        self.admission_timeout = admission_timeout
        self.retry_policy = retry_policy or RetryPolicy()
        self.circuit_failure_threshold = circuit_failure_threshold
        self.circuit_cooldown = circuit_cooldown
        self._retry_if = retry_if or _default_retryable
        self._sleep = sleeper
        self._clock = clock
        self._slots = BoundedSemaphore(max_workers + queue_capacity)
        self._pool = ThreadPoolExecutor(max_workers=max_workers)
        self._lock = RLock()
        self._closed = False
        self._queued = 0
        self._running = 0
        self._accepted = 0
        self._succeeded = 0
        self._failed = 0
        self._retries = 0
        self._rejected = 0
        self._circuits: dict[str, _Circuit] = {}
        self._events: deque[OrchestrationEvent] = deque(maxlen=event_capacity)
        self._worker_state = local()

    def __enter__(self) -> OrchestrationHarness:
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.shutdown()

    def submit(
        self,
        service: str,
        operation: Callable[[], T],
        *,
        retry_safe: bool = False,
        context: TaskContext | None = None,
    ) -> Future[T]:
        """Admit a callback or reject it once the configured queue is full."""
        if not service.strip():
            raise ValueError("service must not be empty.")
        task_context = context or TaskContext()
        with self._lock:
            if self._closed:
                raise HarnessClosedError("Orchestration harness is shutting down.")

        if self.admission_timeout == 0:
            acquired = self._slots.acquire(blocking=False)
        else:
            acquired = self._slots.acquire(timeout=self.admission_timeout)
        if not acquired:
            with self._lock:
                self._rejected += 1
                self._record("rejected", service, task_context, 0)
            raise OverloadedError(
                f"Orchestration capacity is full for service {service!r}."
            )

        with self._lock:
            if self._closed:
                self._slots.release()
                raise HarnessClosedError("Orchestration harness is shutting down.")
            self._accepted += 1
            self._queued += 1
            self._record("queued", service, task_context, 0)
        try:
            future = self._pool.submit(
                self._execute, service, operation, retry_safe, task_context
            )
        except Exception:
            with self._lock:
                self._accepted -= 1
                self._queued -= 1
            self._slots.release()
            raise
        future.add_done_callback(
            lambda completed: self._release_slot(
                completed, service, task_context
            )
        )
        return future

    def run(
        self,
        service: str,
        operation: Callable[[], T],
        *,
        retry_safe: bool = False,
        context: TaskContext | None = None,
    ) -> T:
        """Admit and synchronously wait for one callback."""
        return self.submit(
            service, operation, retry_safe=retry_safe, context=context
        ).result()

    def in_worker(self) -> bool:
        """Return whether the calling thread is executing a harness callback."""
        return bool(getattr(self._worker_state, "active", False))

    def health(self) -> HealthSnapshot:
        """Return a point-in-time view of bounded queue and recovery health."""
        with self._lock:
            return HealthSnapshot(
                max_workers=self.max_workers,
                queue_capacity=self.queue_capacity,
                queued=self._queued,
                running=self._running,
                accepted=self._accepted,
                succeeded=self._succeeded,
                failed=self._failed,
                retries=self._retries,
                rejected=self._rejected,
                circuits={
                    service: circuit.state
                    for service, circuit in self._circuits.items()
                },
                recent_events=tuple(self._events),
            )

    def shutdown(self, *, wait: bool = True, cancel_futures: bool = False) -> None:
        """Stop admission and shut down the worker pool."""
        with self._lock:
            self._closed = True
        self._pool.shutdown(wait=wait, cancel_futures=cancel_futures)

    def _execute(
        self,
        service: str,
        operation: Callable[[], T],
        retry_safe: bool,
        context: TaskContext,
    ) -> T:
        with self._lock:
            self._queued -= 1
            self._running += 1
            self._record("started", service, context, 0)
        max_attempts = self.retry_policy.max_attempts if retry_safe else 1
        was_active = getattr(self._worker_state, "active", False)
        self._worker_state.active = True
        try:
            for attempt in range(1, max_attempts + 1):
                try:
                    self._before_operation(service, context, attempt)
                    result = operation()
                except CircuitOpenError as error:
                    with self._lock:
                        self._rejected += 1
                        self._failed += 1
                        self._record(
                            "rejected", service, context, attempt, type(error).__name__
                        )
                    raise
                except Exception as error:
                    self._failed_attempt(service, context, attempt, error)
                    should_retry = (
                        retry_safe
                        and attempt < max_attempts
                        and self._retry_if(error)
                    )
                    if should_retry:
                        with self._lock:
                            circuit = self._circuits.get(service)
                            if circuit is not None and circuit.state == "open":
                                should_retry = False
                    if should_retry:
                        delay = self.retry_policy.delay(attempt)
                        with self._lock:
                            self._retries += 1
                            self._record(
                                "retry", service, context, attempt, type(error).__name__
                            )
                        self._sleep(delay)
                        continue
                    with self._lock:
                        self._failed += 1
                        self._record(
                            "failed", service, context, attempt, type(error).__name__
                        )
                    raise
                self._operation_succeeded(service, context, attempt)
                return result
            raise AssertionError("retry loop ended without a result or exception")
        finally:
            self._worker_state.active = was_active
            with self._lock:
                self._running -= 1

    def _before_operation(
        self, service: str, context: TaskContext, attempt: int
    ) -> None:
        with self._lock:
            circuit = self._circuits.setdefault(service, _Circuit())
            if circuit.state == "open":
                if self._clock() < circuit.open_until:
                    raise CircuitOpenError(
                        f"Circuit for {service!r} is open until cooldown expires."
                    )
                circuit.state = "half-open"
                self._record("circuit_half_open", service, context, attempt)
            elif circuit.state == "half-open":
                raise CircuitOpenError(
                    f"Circuit for {service!r} already has a recovery probe."
                )

    def _failed_attempt(
        self,
        service: str,
        context: TaskContext,
        attempt: int,
        error: Exception,
    ) -> None:
        with self._lock:
            circuit = self._circuits.setdefault(service, _Circuit())
            was_open = circuit.state == "open"
            if circuit.state == "half-open":
                circuit.state = "open"
                circuit.open_until = self._clock() + self.circuit_cooldown
                self._record(
                    "circuit_open", service, context, attempt, type(error).__name__
                )
                return
            if not self._retry_if(error):
                return
            if self.circuit_failure_threshold <= 1:
                circuit.state = "open"
                circuit.open_until = self._clock() + self.circuit_cooldown
            else:
                circuit.consecutive_failures += 1
                if circuit.consecutive_failures >= self.circuit_failure_threshold:
                    circuit.state = "open"
                    circuit.open_until = self._clock() + self.circuit_cooldown
            if circuit.state == "open" and not was_open:
                self._record(
                    "circuit_open", service, context, attempt, type(error).__name__
                )

    def _operation_succeeded(
        self, service: str, context: TaskContext, attempt: int
    ) -> None:
        with self._lock:
            circuit = self._circuits.setdefault(service, _Circuit())
            was_open = circuit.state != "closed"
            circuit.state = "closed"
            circuit.consecutive_failures = 0
            circuit.open_until = 0.0
            self._succeeded += 1
            if was_open:
                self._record("circuit_closed", service, context, attempt)
            self._record("succeeded", service, context, attempt)

    def _record(
        self,
        name: str,
        service: str,
        context: TaskContext,
        attempt: int,
        error_type: str | None = None,
    ) -> None:
        self._events.append(
            OrchestrationEvent(
                timestamp=datetime.now(timezone.utc).isoformat(),
                name=name,
                service=service,
                task_id=context.task_id,
                parent_task_id=context.parent_task_id,
                attempt=attempt,
                queued=self._queued,
                running=self._running,
                error_type=error_type,
            )
        )

    def _release_slot(
        self,
        future: Future[object],
        service: str,
        context: TaskContext,
    ) -> None:
        if future.cancelled():
            with self._lock:
                self._queued -= 1
                self._rejected += 1
                self._record("cancelled", service, context, 0)
        self._slots.release()
