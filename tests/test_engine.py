"""Unit tests for agent_epistemic_verifier.engine."""

import pytest
from agent_epistemic_verifier.engine import EpistemicVerifierEngine
from agent_epistemic_verifier.types import (
    ActionVerdict,
    EvidenceType,
    InvariantRule,
    TaintLevel,
    ToolCall,
    ToolResult,
)


def test_engine_assert_claim_and_ledger_sealing():
    engine = EpistemicVerifierEngine(name="TestEngine")
    verdict, prop, alert = engine.assert_claim(
        statement="Database write replica is online",
        agent_id="agent-infra",
        confidence=0.99,
        entrenchment=0.8,
    )

    assert verdict == ActionVerdict.ALLOW
    assert prop.prop_id.startswith("prop-")
    assert alert is None
    assert len(engine.ledger.proofs) == 1

    valid, err = engine.audit_ledger()
    assert valid is True
    assert engine.get_merkle_root() != ""


def test_engine_belief_revision_flow():
    engine = EpistemicVerifierEngine()
    engine.assert_claim("Payment gateway is reachable", entrenchment=0.5)

    # Revise with conflicting truth
    res = engine.revise_belief("Payment gateway is not reachable", entrenchment=0.9)
    assert res.agm_compliant is True
    assert len(res.retracted_prop_ids) == 1
    assert len(engine.ledger.proofs) == 2


def test_engine_modal_query():
    engine = EpistemicVerifierEngine()
    engine.setup_epistemic_world("w_live", {"oracle_valid": True})
    engine.setup_epistemic_world("w_fork", {"oracle_valid": False})

    engine.add_agent_accessibility("solver-1", "w_live", "w_live")
    engine.add_agent_accessibility("solver-2", "w_live", "w_fork")

    # In w_live, solver-1 knows oracle_valid
    assert engine.query_knowledge("solver-1", "oracle_valid", "w_live") is True

    # solver-2 accesses w_fork where oracle_valid is False, so does NOT know
    assert engine.query_knowledge("solver-2", "oracle_valid", "w_live") is False
    # But solver-2 considers it possible
    assert engine.query_possibility("solver-2", "oracle_valid", "w_live") is True


def test_engine_tool_call_precondition_verification():
    engine = EpistemicVerifierEngine()
    rule = InvariantRule(
        rule_id="rule-transfer-limit",
        name="Transfer limit check",
        description="Amount must be under 1000",
        condition_expr="args['amount'] <= 1000",
    )

    call_valid = ToolCall(
        call_id="call-1",
        tool_name="vault.transfer",
        arguments={"amount": 500, "recipient": "0x123"},
    )
    proof_valid = engine.verify_tool_call(call_valid, pre_conditions=[rule])
    assert proof_valid.verdict == ActionVerdict.ALLOW
    assert len(proof_valid.violations) == 0

    call_invalid = ToolCall(
        call_id="call-2",
        tool_name="vault.transfer",
        arguments={"amount": 5000, "recipient": "0x123"},
    )
    proof_invalid = engine.verify_tool_call(call_invalid, pre_conditions=[rule])
    assert proof_invalid.verdict == ActionVerdict.BLOCK
    assert len(proof_invalid.violations) == 1


def test_engine_tool_result_canary_leak_defense():
    engine = EpistemicVerifierEngine()
    canary = engine.taint_tracker.generate_canary("user_auth_token")

    result = ToolResult(
        call_id="call-3",
        tool_name="shell.exec",
        output=f"stdout: dumping env... {canary.token_value}",
    )
    proof = engine.verify_tool_result(result)
    assert proof.verdict == ActionVerdict.BLOCK
    assert any(v.get("type") == "CANARY_EXFILTRATION" for v in proof.violations)
