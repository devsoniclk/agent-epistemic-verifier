"""
Interactive Demonstration of agent-epistemic-verifier.
Walks through epistemic graph grounding, AGM belief revision, modal S5 checks,
hallucination firewall quarantine, and cryptographic proof sealing.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agent_epistemic_verifier.engine import EpistemicVerifierEngine
from agent_epistemic_verifier.types import (
    ActionVerdict,
    EvidenceType,
    InvariantRule,
    ToolCall,
)


def run_demo() -> None:
    print("=================================================================")
    print("   agent-epistemic-verifier — Multi-Agent Epistemic Truth Demo   ")
    print("=================================================================\n")

    engine = EpistemicVerifierEngine(name="DemoVerifier")

    # Step 1: Register Empirical Evidence
    print("[1] Registering Empirical Grounding Evidence...")
    ev1 = engine.register_evidence(
        source="system_telemetry",
        evidence_type=EvidenceType.OBSERVATION,
        payload={"cluster_id": "us-east-1", "nodes_online": 32, "latency_ms": 1.4},
        confidence=0.99,
    )
    print(f"  ✓ Evidence node created: {ev1.evidence_id} (confidence: {ev1.confidence})")

    # Step 2: Assert Grounded Propositions
    print("\n[2] Asserting Grounded Propositions through Hallucination Firewall...")
    verdict1, p1, alert1 = engine.assert_claim(
        statement="Cluster nodes are all operational",
        agent_id="agent-monitor",
        confidence=0.99,
        evidence_ids=[ev1.evidence_id],
        entrenchment=0.8,
    )
    print(f"  ✓ Proposition 1: '{p1.statement}' -> Verdict: {verdict1.value} (ID: {p1.prop_id})")

    verdict2, p2, alert2 = engine.assert_claim(
        statement="Safe to dispatch high-throughput workloads",
        agent_id="agent-planner",
        confidence=0.95,
        premise_ids=[p1.prop_id],
        entrenchment=0.6,
    )
    print(f"  ✓ Proposition 2: '{p2.statement}' -> Verdict: {verdict2.value} (Depends on: {p1.prop_id})")

    # Step 3: Intercept Hallucinated / Fabricated Claims
    print("\n[3] Intercepting Fabricated Claim from Rogue Agent...")
    verdict3, p3, alert3 = engine.assert_claim(
        statement="All user billing payments authorized",
        agent_id="agent-untrusted",
        confidence=1.0,
        premise_ids=["fabricated_evidence_12345"],  # Non-existent premise
        entrenchment=0.3,
    )
    print(f"  ✗ Proposition 3: '{p3.statement}'")
    print(f"    Verdict: {verdict3.value}")
    if alert3:
        print(f"    Firewall Alert: {alert3.reason} (Severity: {alert3.severity})")

    # Step 4: Formal AGM Belief Revision (Levi Identity)
    print("\n[4] Performing Formal AGM Belief Revision...")
    print("  Asserting conflicting observation with higher entrenchment (0.9 > 0.8)...")
    rev_res = engine.revise_belief(
        statement="Cluster nodes are not all operational",
        agent_id="agent-sre",
        confidence=0.99,
        entrenchment=0.9,
    )
    print(f"  ✓ Revision Status: {'SUCCESS' if rev_res.agm_compliant else 'REJECTED'}")
    print(f"  ✓ Retracted Prior Beliefs: {rev_res.retracted_prop_ids}")
    print(f"  ✓ Added New Verified Belief: {rev_res.added_prop_ids}")

    # Step 5: Modal Epistemic Logic (Kripke Semantics S5)
    print("\n[5] Modal Epistemic Logic Audit across Kripke Worlds...")
    engine.setup_epistemic_world("w_live", {"api_healthy": True}, "Live Production World")
    engine.setup_epistemic_world("w_failover", {"api_healthy": False}, "Failover Drill World")

    engine.add_agent_accessibility("agent-lead", "w_live", "w_live")
    engine.add_agent_accessibility("agent-junior", "w_live", "w_failover")

    lead_knows = engine.query_knowledge("agent-lead", "api_healthy", "w_live")
    junior_knows = engine.query_knowledge("agent-junior", "api_healthy", "w_live")
    junior_possible = engine.query_possibility("agent-junior", "api_healthy", "w_live")

    print(f"  ✓ Box_lead (api_healthy in w_live):     {lead_knows} (Knowledge confirmed)")
    print(f"  ✓ Box_junior (api_healthy in w_live):   {junior_knows} (Junior has uncertainty)")
    print(f"  ✓ Diamond_junior (api_healthy):         {junior_possible} (Considers possible)")

    # Step 6: Cryptographic Ledger Audit
    print("\n[6] Cryptographic Ledger & Merkle Root Verification...")
    valid, err = engine.audit_ledger()
    print(f"  ✓ SHA-256 Hash-Chain Integrity:       {'VALID' if valid else 'CORRUPT'}")
    print(f"  ✓ Total Sealed Proofs:                 {len(engine.ledger.proofs)}")
    print(f"  ✓ Merkle State Root:                   {engine.get_merkle_root()}")

    print("\n=================================================================")
    print("   Epistemic Verification Demonstration Successfully Complete!   ")
    print("=================================================================\n")


if __name__ == "__main__":
    run_demo()
