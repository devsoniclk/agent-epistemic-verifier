"""Unit tests for agent_epistemic_verifier.ledger."""

import pytest
from agent_epistemic_verifier.ledger import CryptographicLedger
from agent_epistemic_verifier.types import (
    ActionVerdict,
    CircuitBreakerState,
    TaintLevel,
    VerificationProof,
)


def test_append_and_verify_proof_chain():
    ledger = CryptographicLedger()

    p1 = VerificationProof(
        proof_id="prf-1",
        call_id="c1",
        tool_name="tool_1",
        verdict=ActionVerdict.ALLOW,
        violations=[],
        taint_level=TaintLevel.CLEAN,
        circuit_state=CircuitBreakerState.VERIFIED,
        state_hash="",
        parent_hash="",
    )
    ledger.append_proof(p1)

    p2 = VerificationProof(
        proof_id="prf-2",
        call_id="c2",
        tool_name="tool_2",
        verdict=ActionVerdict.ALLOW,
        violations=[],
        taint_level=TaintLevel.CLEAN,
        circuit_state=CircuitBreakerState.VERIFIED,
        state_hash="",
        parent_hash="",
    )
    ledger.append_proof(p2)

    assert len(ledger.proofs) == 2
    assert p2.parent_hash == p1.state_hash

    is_valid, err = ledger.verify_chain_integrity()
    assert is_valid is True
    assert err is None


def test_tamper_detection_in_ledger():
    ledger = CryptographicLedger()

    p1 = VerificationProof(
        proof_id="prf-1",
        call_id="c1",
        tool_name="tool_1",
        verdict=ActionVerdict.ALLOW,
        violations=[],
        taint_level=TaintLevel.CLEAN,
        circuit_state=CircuitBreakerState.VERIFIED,
        state_hash="",
        parent_hash="",
    )
    ledger.append_proof(p1)

    # Tamper with p1
    p1.verdict = ActionVerdict.BLOCK

    is_valid, err = ledger.verify_chain_integrity()
    assert is_valid is False
    assert "Digest mismatch" in err


def test_merkle_root_calculation():
    ledger = CryptographicLedger()
    root_empty = ledger.compute_merkle_root()
    assert root_empty == CryptographicLedger.GENESIS_HASH

    for i in range(4):
        p = VerificationProof(
            proof_id=f"prf-{i}",
            call_id=f"c-{i}",
            tool_name="tool",
            verdict=ActionVerdict.ALLOW,
            violations=[],
            taint_level=TaintLevel.CLEAN,
            circuit_state=CircuitBreakerState.VERIFIED,
            state_hash="",
            parent_hash="",
        )
        ledger.append_proof(p)

    root = ledger.compute_merkle_root()
    assert isinstance(root, str)
    assert len(root) == 64
