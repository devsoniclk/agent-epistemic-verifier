"""
FastMCP Server implementation for agent-epistemic-verifier.
Exposes epistemic truth-maintenance, AGM belief revision, and modal logic tools to LLM agent hosts.
"""

from __future__ import annotations

import json
import sys
from typing import Any, Dict, List, Optional

from agent_epistemic_verifier import __version__
from agent_epistemic_verifier.engine import EpistemicVerifierEngine
from agent_epistemic_verifier.types import (
    ActionVerdict,
    EvidenceType,
    InvariantRule,
    ToolCall,
)


class EpistemicMCPServer:
    """
    Standards-compliant Model Context Protocol (MCP) server for Epistemic Verification.
    Can be run via stdio transport or directly embedded in Python runtimes.
    """

    def __init__(self, engine: Optional[EpistemicVerifierEngine] = None) -> None:
        self.engine = engine or EpistemicVerifierEngine()

    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        """Return MCP schema tool definitions."""
        return [
            {
                "name": "epistemic_assert_claim",
                "description": "Assert a candidate proposition into the swarm's epistemic belief network through the hallucination firewall.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "statement": {"type": "string", "description": "The textual factual claim."},
                        "agent_id": {"type": "string", "description": "Identifier of the asserting agent."},
                        "confidence": {"type": "number", "description": "Confidence level between 0.0 and 1.0."},
                        "entrenchment": {"type": "number", "description": "AGM epistemic entrenchment degree between 0.0 and 1.0."},
                        "premise_ids": {"type": "array", "items": {"type": "string"}, "description": "IDs of prerequisite premises."},
                    },
                    "required": ["statement"],
                },
            },
            {
                "name": "epistemic_revise_belief",
                "description": "Perform an AGM belief revision via the Levi identity, resolving contradictions via epistemic entrenchment.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "statement": {"type": "string", "description": "New proposition statement to incorporate."},
                        "entrenchment": {"type": "number", "description": "Degree of entrenchment."},
                    },
                    "required": ["statement"],
                },
            },
            {
                "name": "epistemic_modal_query",
                "description": "Query modal epistemic properties (Agent knowledge Box_i or possibility Diamond_i) across Kripke worlds.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "agent_id": {"type": "string", "description": "Agent identifier."},
                        "prop_id": {"type": "string", "description": "Target proposition ID."},
                        "world_id": {"type": "string", "description": "Current world ID."},
                    },
                    "required": ["agent_id", "prop_id", "world_id"],
                },
            },
            {
                "name": "epistemic_audit_ledger",
                "description": "Verify cryptographic SHA-256 hash-chain integrity of all epistemic verification proofs and return the Merkle root.",
                "inputSchema": {
                    "type": "object",
                    "properties": {},
                },
            },
        ]

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Dispatch tool call to corresponding epistemic engine method."""
        if name == "epistemic_assert_claim":
            verdict, prop, alert = self.engine.assert_claim(
                statement=arguments["statement"],
                agent_id=arguments.get("agent_id", "mcp-agent"),
                confidence=arguments.get("confidence", 1.0),
                entrenchment=arguments.get("entrenchment", 0.5),
                premise_ids=arguments.get("premise_ids", []),
            )
            return {
                "verdict": verdict.value,
                "proposition": prop.to_dict(),
                "alert": alert.to_dict() if alert else None,
                "merkle_root": self.engine.get_merkle_root(),
            }

        elif name == "epistemic_revise_belief":
            res = self.engine.revise_belief(
                statement=arguments["statement"],
                entrenchment=arguments.get("entrenchment", 0.5),
            )
            return res.to_dict()

        elif name == "epistemic_modal_query":
            aid = arguments["agent_id"]
            pid = arguments["prop_id"]
            wid = arguments["world_id"]
            knows = self.engine.query_knowledge(aid, pid, wid)
            possible = self.engine.query_possibility(aid, pid, wid)
            return {
                "agent_id": aid,
                "prop_id": pid,
                "world_id": wid,
                "knows": knows,
                "considers_possible": possible,
            }

        elif name == "epistemic_audit_ledger":
            valid, err = self.engine.audit_ledger()
            return {
                "chain_valid": valid,
                "error": err,
                "proofs_count": len(self.engine.ledger.proofs),
                "merkle_root": self.engine.get_merkle_root(),
            }

        raise ValueError(f"Unknown tool name: {name}")


def run_stdio_server() -> None:
    """Run JSON-RPC stdio protocol loop."""
    server = EpistemicMCPServer()
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            req = json.loads(line)
            method = req.get("method")
            req_id = req.get("id")

            if method == "tools/list":
                resp = {"jsonrpc": "2.0", "id": req_id, "result": {"tools": server.get_tool_definitions()}}
            elif method == "tools/call":
                params = req.get("params", {})
                name = params.get("name")
                args = params.get("arguments", {})
                res = server.call_tool(name, args)
                resp = {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(res)}]}}
            else:
                resp = {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}

            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
        except Exception as e:
            sys.stderr.write(f"Error handling MCP request: {e}\n")


if __name__ == "__main__":
    run_stdio_server()
