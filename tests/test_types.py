"""Unit tests for agent_epistemic_verifier.types."""

import pytest
from agent_epistemic_verifier.types import (
    ActionVerdict,
    CanaryToken,
    CircuitBreakerState,
    EpistemicStatus,
    EvidenceNode,
    EvidenceType,
    HallucinationAlert,
    InvariantRule,
    KripkeFrame,
    KripkeWorld,
    ModalOperator,
    Proposition,
    RevisionOperation,
    RevisionResult,
    TaintLevel,
    ToolCall,
    ToolResult,
    VerificationProof,
    ViolationType,
)


def test_taint_level_lattice_join():
    assert TaintLevel.CLEAN.join(TaintLevel.SENSITIVE) == TaintLevel.SENSITIVE
    assert TaintLevel.SENSITIVE.join(TaintLevel.UNTRUSTED) == TaintLevel.UNTRUSTED
    assert TaintLevel.UNTRUSTED.join(TaintLevel.MALICIOUS) == TaintLevel.MALICIOUS
    assert TaintLevel.MALICIOUS.join(TaintLevel.CLEAN) == TaintLevel.MALICIOUS


def test_proposition_serialization():
    p = Proposition(
        prop_id="p1",
        statement="Database cluster replica is healthy",
        confidence=0.98,
        premise_ids=["p0"],
        entrenchment=0.8,
        status=EpistemicStatus.ACCEPTED,
    )
    d = p.to_dict()
    assert d["prop_id"] == "p1"
    assert d["status"] == "ACCEPTED"
    assert d["confidence"] == 0.98
    assert d["entrenchment"] == 0.8


def test_evidence_node_serialization():
    ev = EvidenceNode(
        evidence_id="e1",
        source="system_monitor",
        evidence_type=EvidenceType.OBSERVATION,
        payload={"ping_ms": 12},
        confidence=0.99,
    )
    d = ev.to_dict()
    assert d["evidence_id"] == "e1"
    assert d["evidence_type"] == "OBSERVATION"


def test_revision_result_serialization():
    rev = RevisionResult(
        operation=RevisionOperation.REVISION,
        target_prop_id="p2",
        retracted_prop_ids=["p1"],
        added_prop_ids=["p2"],
        agm_compliant=True,
    )
    d = rev.to_dict()
    assert d["operation"] == "REVISION"
    assert d["agm_compliant"] is True


def test_verification_proof_hash_computation():
    proof = VerificationProof(
        proof_id="prf-1",
        call_id="call-1",
        tool_name="test_tool",
        verdict=ActionVerdict.ALLOW,
        violations=[],
        taint_level=TaintLevel.CLEAN,
        circuit_state=CircuitBreakerState.VERIFIED,
        state_hash="",
        parent_hash="0" * 64,
        timestamp=1000.0,
    )
    h1 = proof.compute_hash()
    assert isinstance(h1, str)
    assert len(h1) == 64
    proof.timestamp = 2000.0
    h2 = proof.compute_hash()
    assert h1 != h2
