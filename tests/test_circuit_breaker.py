"""Unit tests for agent_epistemic_verifier.circuit_breaker."""

import pytest
from agent_epistemic_verifier.circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerState,
    CircuitBreakerTrippedError,
)


def test_initial_state_and_verification():
    cb = CircuitBreaker()
    assert cb.state == CircuitBreakerState.ARMED

    cb.mark_verified()
    assert cb.state == CircuitBreakerState.VERIFIED


def test_trip_and_guard():
    cb = CircuitBreaker()
    cb.trip("Safety invariant violated: unexpected egress socket")

    assert cb.state == CircuitBreakerState.TRIPPED
    assert "unexpected egress" in cb.trip_reason

    with pytest.raises(CircuitBreakerTrippedError):
        cb.assert_executable()


def test_quarantine_and_reset():
    cb = CircuitBreaker()
    cb.quarantine("Suspicious canary detected")
    assert cb.state == CircuitBreakerState.QUARANTINED

    cb.reset()
    assert cb.state == CircuitBreakerState.ARMED
    assert cb.trip_reason is None
    cb.assert_executable()  # Should not raise
