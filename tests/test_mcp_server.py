"""Unit tests for agent_epistemic_verifier.mcp_server."""

import pytest
from agent_epistemic_verifier.mcp_server import EpistemicMCPServer


def test_mcp_server_tool_definitions():
    server = EpistemicMCPServer()
    defs = server.get_tool_definitions()
    assert len(defs) == 4
    tool_names = [t["name"] for t in defs]
    assert "epistemic_assert_claim" in tool_names
    assert "epistemic_revise_belief" in tool_names
    assert "epistemic_modal_query" in tool_names
    assert "epistemic_audit_ledger" in tool_names


def test_mcp_server_assert_claim():
    server = EpistemicMCPServer()
    res = server.call_tool("epistemic_assert_claim", {
        "statement": "Redis latency is under 5ms",
        "agent_id": "mcp-tester",
        "confidence": 0.98,
        "entrenchment": 0.6,
    })
    assert res["verdict"] == "ALLOW"
    assert res["proposition"]["statement"] == "Redis latency is under 5ms"
    assert "merkle_root" in res


def test_mcp_server_revise_belief():
    server = EpistemicMCPServer()
    res = server.call_tool("epistemic_revise_belief", {
        "statement": "Primary replica failover triggered",
        "entrenchment": 0.8,
    })
    assert res["operation"] == "REVISION"
    assert res["agm_compliant"] is True


def test_mcp_server_modal_query():
    server = EpistemicMCPServer()
    server.engine.setup_epistemic_world("w1", {"valid": True})
    server.engine.add_agent_accessibility("agent-x", "w1", "w1")

    res = server.call_tool("epistemic_modal_query", {
        "agent_id": "agent-x",
        "prop_id": "valid",
        "world_id": "w1",
    })
    assert res["knows"] is True
    assert res["considers_possible"] is True


def test_mcp_server_audit_ledger():
    server = EpistemicMCPServer()
    res = server.call_tool("epistemic_audit_ledger", {})
    assert res["chain_valid"] is True
    assert "merkle_root" in res


def test_mcp_server_unknown_tool():
    server = EpistemicMCPServer()
    with pytest.raises(ValueError):
        server.call_tool("non_existent_tool", {})
