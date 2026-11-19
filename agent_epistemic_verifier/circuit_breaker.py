"""
Deterministic Circuit Breaker State Machine for Agent Execution.
Halts tool execution immediately upon safety invariant violations.
"""

from __future__ import annotations

import time
from typing import Any, Callable, Dict, List, Optional

from agent_epistemic_verifier.types import (
    ActionVerdict,
    CircuitBreakerState,
    ViolationType,
)


class CircuitBreakerTrippedError(Exception):
    """Raised when an action is attempted while the circuit breaker is TRIPPED."""
    pass


class EpistemicCircuitBreaker:
    """
    Manages deterministic execution safety states.
    Guarantees no tool runs once safety contracts are violated.
    """

    def __init__(
        self,
        max_violations: int = 1,
        auto_reset_seconds: Optional[float] = None,
        strict_mode: bool = True,
    ) -> None:
        self.max_violations = max_violations
        self.auto_reset_seconds = auto_reset_seconds
        self.strict_mode = strict_mode

        self.state: CircuitBreakerState = CircuitBreakerState.ARMED
        self.violation_count: int = 0
        self.total_violations: int = 0
        self.last_trip_time: Optional[float] = None
        self.last_trip_reason: Optional[str] = None
        self.transition_history: List[Dict[str, Any]] = []

        self._record_transition(CircuitBreakerState.ARMED, "Initial system arming")

    @property
    def trip_reason(self) -> Optional[str]:
        return self.last_trip_reason

    def _record_transition(self, new_state: CircuitBreakerState, reason: str) -> None:
        """Record state transition in memory."""
        self.state = new_state
        self.transition_history.append({
            "state": new_state.value,
            "reason": reason,
            "timestamp": time.time(),
            "violation_count": self.violation_count,
        })

    def check_state(self) -> CircuitBreakerState:
        """Check current state, handling optional auto-reset if cooldown elapsed."""
        if self.state in (CircuitBreakerState.TRIPPED, CircuitBreakerState.QUARANTINED):
            if self.auto_reset_seconds and self.last_trip_time:
                if (time.time() - self.last_trip_time) >= self.auto_reset_seconds:
                    self._record_transition(CircuitBreakerState.ARMED, "Cooldown elapsed: auto-resetting")
                    self.violation_count = 0
        return self.state

    def record_success(self) -> None:
        """Record successful verification cycle."""
        self.check_state()
        if self.state == CircuitBreakerState.ARMED:
            self._record_transition(CircuitBreakerState.VERIFIED, "Preconditions verified")
            # Return to armed for next operation
            self.state = CircuitBreakerState.ARMED
        self.violation_count = 0

    def mark_verified(self) -> None:
        """Convenience method to set VERIFIED state."""
        self.state = CircuitBreakerState.VERIFIED

    def record_violation(self, violations: List[Dict[str, Any]]) -> CircuitBreakerState:
        """
        Record invariant violation(s) and trip circuit breaker if thresholds reached.
        """
        self.check_state()
        self.violation_count += len(violations)
        self.total_violations += len(violations)

        has_critical = any(v.get("severity") == "CRITICAL" for v in violations)
        has_quarantine = any(v.get("type") == ViolationType.TAINT_SINK_LEAK.value for v in violations)

        reasons = [v.get("details", v.get("type", "unknown")) for v in violations]
        combined_reason = "; ".join(reasons)

        if has_critical or self.violation_count >= self.max_violations:
            self.last_trip_time = time.time()
            self.last_trip_reason = combined_reason
            self._record_transition(CircuitBreakerState.TRIPPED, f"Tripped: {combined_reason}")
            return CircuitBreakerState.TRIPPED

        if has_quarantine:
            self.last_trip_time = time.time()
            self.last_trip_reason = combined_reason
            self._record_transition(CircuitBreakerState.QUARANTINED, f"Quarantined: {combined_reason}")
            return CircuitBreakerState.QUARANTINED

        return self.state

    def trip(self, reason: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """Trip circuit breaker with reason."""
        self.last_trip_time = time.time()
        self.last_trip_reason = reason
        self._record_transition(CircuitBreakerState.TRIPPED, reason)

    def quarantine(self, reason: str) -> None:
        """Quarantine circuit breaker with reason."""
        self.last_trip_time = time.time()
        self.last_trip_reason = reason
        self._record_transition(CircuitBreakerState.QUARANTINED, reason)

    def force_trip(self, reason: str) -> None:
        """Manually force the circuit breaker into TRIPPED state."""
        self.trip(reason)

    def force_quarantine(self, reason: str) -> None:
        """Place agent into quarantine state."""
        self.quarantine(reason)

    def reset(self, operator: str = "operator") -> None:
        """Manually reset the circuit breaker back to ARMED."""
        self.violation_count = 0
        self.last_trip_reason = None
        self._record_transition(CircuitBreakerState.ARMED, f"Manual reset by {operator}")

    def revert(self, reason: str = "Rollback requested") -> None:
        """Mark circuit breaker state as REVERTED to trigger checkpoint rollback."""
        self._record_transition(CircuitBreakerState.REVERTED, reason)

    def assert_executable(self) -> None:
        """Raise CircuitBreakerTrippedError if circuit is tripped or quarantined."""
        st = self.check_state()
        if st == CircuitBreakerState.TRIPPED:
            raise CircuitBreakerTrippedError(f"Circuit breaker is TRIPPED: {self.last_trip_reason}")
        if st == CircuitBreakerState.QUARANTINED:
            raise CircuitBreakerTrippedError(f"Circuit breaker is QUARANTINED: {self.last_trip_reason}")

    @property
    def is_tripped(self) -> bool:
        return self.check_state() == CircuitBreakerState.TRIPPED

    @property
    def is_quarantined(self) -> bool:
        return self.check_state() == CircuitBreakerState.QUARANTINED

    @property
    def is_operational(self) -> bool:
        state = self.check_state()
        return state in (CircuitBreakerState.ARMED, CircuitBreakerState.VERIFIED)


# Standard alias
CircuitBreaker = EpistemicCircuitBreaker
