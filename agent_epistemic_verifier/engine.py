"""
Unified Epistemic Verification Engine for Autonomous AI Agent Swarms.
Coordinates Epistemic Graph, AGM Belief Revision, Modal S5 Logic,
Hallucination Firewall, Runtime Symbolic AST, Taint Tracking & Cryptographic Ledger.
"""

from __future__ import annotations

import time
import uuid
from typing import Any, Dict, List, Optional, Set, Tuple

from agent_epistemic_verifier.belief_revision import BeliefRevisionEngine
from agent_epistemic_verifier.circuit_breaker import CircuitBreaker
from agent_epistemic_verifier.epistemic_graph import EpistemicGraph
from agent_epistemic_verifier.hallucination_firewall import HallucinationFirewall
from agent_epistemic_verifier.ledger import CryptographicLedger
from agent_epistemic_verifier.modal_validator import ModalTruthValidator
from agent_epistemic_verifier.symbolic_ast import SymbolicASTEvaluator
from agent_epistemic_verifier.taint_tracker import TaintTracker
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
    Proposition,
    RevisionResult,
    TaintLevel,
    ToolCall,
    ToolResult,
    VerificationProof,
    ViolationType,
)


class EpistemicVerifierEngine:
    """
    High-assurance unified epistemic verification system.
    Guarantees formal truth maintenance, AGM-compliant belief evolution,
    zero-leak taint confinement, and tamper-evident cryptographic execution proofs.
    """

    def __init__(
        self,
        name: str = "EpistemicVerifier",
        max_quarantine_threshold: int = 3,
    ) -> None:
        self.name = name
        self.graph = EpistemicGraph()
        self.belief_engine = BeliefRevisionEngine(self.graph)
        self.modal_validator = ModalTruthValidator()
        self.circuit_breaker = CircuitBreaker()
        self.firewall = HallucinationFirewall(
            graph=self.graph,
            modal_validator=self.modal_validator,
            circuit_breaker=self.circuit_breaker,
            max_quarantine_threshold=max_quarantine_threshold,
        )
        self.ast_evaluator = SymbolicASTEvaluator()
        self.taint_tracker = TaintTracker()
        self.ledger = CryptographicLedger()

    # -------------------------------------------------------------------------
    # Epistemic Truth & Belief Operations
    # -------------------------------------------------------------------------

    def register_evidence(
        self,
        source: str,
        evidence_type: EvidenceType,
        payload: Any,
        confidence: float = 1.0,
        signature: Optional[str] = None,
    ) -> EvidenceNode:
        """Register empirical evidence or ground truth attestation."""
        eid = f"ev-{uuid.uuid4().hex[:8]}"
        ev = EvidenceNode(
            evidence_id=eid,
            source=source,
            evidence_type=evidence_type,
            payload=payload,
            confidence=confidence,
            signature=signature,
        )
        self.graph.add_evidence(ev)
        return ev

    def assert_claim(
        self,
        statement: str,
        agent_id: str = "agent-system",
        confidence: float = 1.0,
        premise_ids: Optional[List[str]] = None,
        evidence_ids: Optional[List[str]] = None,
        entrenchment: float = 0.5,
        negation_id: Optional[str] = None,
        current_world_id: Optional[str] = None,
    ) -> Tuple[ActionVerdict, Proposition, Optional[HallucinationAlert]]:
        """
        Assert a proposition into the epistemic network through the Hallucination Firewall.
        If accepted, it is registered in the EpistemicGraph.
        If quarantined, a HallucinationAlert is generated and recorded.
        """
        pid = f"prop-{uuid.uuid4().hex[:8]}"
        prop = Proposition(
            prop_id=pid,
            statement=statement,
            confidence=confidence,
            premise_ids=premise_ids or [],
            evidence_ids=evidence_ids or [],
            negation_id=negation_id,
            entrenchment=entrenchment,
            status=EpistemicStatus.ACCEPTED,
            author_agent=agent_id,
        )

        verdict, alert = self.firewall.inspect_claim(
            proposition=prop,
            agent_id=agent_id,
            current_world_id=current_world_id,
        )

        if verdict == ActionVerdict.ALLOW:
            self.graph.add_proposition(prop)

        # Log verification proof to cryptographic ledger
        proof = VerificationProof(
            proof_id=f"proof-{uuid.uuid4().hex[:8]}",
            call_id=pid,
            tool_name="epistemic.assert_claim",
            verdict=verdict,
            violations=[alert.to_dict()] if alert else [],
            taint_level=TaintLevel.CLEAN if verdict == ActionVerdict.ALLOW else TaintLevel.UNTRUSTED,
            circuit_state=self.circuit_breaker.state,
            state_hash="",
            parent_hash="",
            metadata={"statement": statement, "agent_id": agent_id, "verdict": verdict.value},
        )
        self.ledger.append_proof(proof)

        return verdict, prop, alert

    def revise_belief(
        self,
        statement: str,
        agent_id: str = "agent-system",
        confidence: float = 1.0,
        entrenchment: float = 0.5,
        premise_ids: Optional[List[str]] = None,
        negation_id: Optional[str] = None,
    ) -> RevisionResult:
        r"""
        Perform an AGM belief revision ($K * \phi$) via the Levi identity.
        Incorporate candidate belief while guaranteeing consistency.
        """
        pid = f"prop-{uuid.uuid4().hex[:8]}"
        prop = Proposition(
            prop_id=pid,
            statement=statement,
            confidence=confidence,
            premise_ids=premise_ids or [],
            entrenchment=entrenchment,
            negation_id=negation_id,
            author_agent=agent_id,
        )
        res = self.belief_engine.revise(prop)

        proof = VerificationProof(
            proof_id=f"proof-{uuid.uuid4().hex[:8]}",
            call_id=pid,
            tool_name="epistemic.revise_belief",
            verdict=ActionVerdict.ALLOW if res.agm_compliant else ActionVerdict.BLOCK,
            violations=[] if res.agm_compliant else [{"type": "ENTRENCHMENT_CONFLICT", "details": res.details}],
            taint_level=TaintLevel.CLEAN,
            circuit_state=self.circuit_breaker.state,
            state_hash="",
            parent_hash="",
            metadata={"operation": "REVISION", "statement": statement},
        )
        self.ledger.append_proof(proof)

        return res

    def contract_belief(self, prop_id: str, reason: str = "AGM Contraction") -> RevisionResult:
        r"""Perform an AGM belief contraction ($K \div \phi$)."""
        return self.belief_engine.contract(prop_id, reason=reason)

    # -------------------------------------------------------------------------
    # Modal Epistemic Logic Operations (Kripke S5)
    # -------------------------------------------------------------------------

    def setup_epistemic_world(self, world_id: str, valuation: Dict[str, bool], description: str = "") -> None:
        """Register a possible epistemic world."""
        world = KripkeWorld(world_id=world_id, valuation=valuation, description=description)
        self.modal_validator.add_world(world)

    def add_agent_accessibility(self, agent_id: str, world_from: str, world_to: str) -> None:
        """Define an epistemic accessibility relation between two possible worlds."""
        self.modal_validator.add_accessibility(agent_id, world_from, world_to, enforce_s5=True)

    def query_knowledge(self, agent_id: str, prop_id: str, world_id: str) -> bool:
        """Evaluate Box_i phi (Agent i knows phi in world_id)."""
        return self.modal_validator.agent_knows(agent_id, prop_id, world_id)

    def query_possibility(self, agent_id: str, prop_id: str, world_id: str) -> bool:
        """Evaluate Diamond_i phi (Agent i considers phi possible in world_id)."""
        return self.modal_validator.agent_considers_possible(agent_id, prop_id, world_id)

    def query_common_knowledge(self, group: List[str], prop_id: str, world_id: str) -> bool:
        """Evaluate C_G phi (It is common knowledge among group G that phi)."""
        return self.modal_validator.common_knowledge(group, prop_id, world_id)

    # -------------------------------------------------------------------------
    # Runtime Pre/Post-Condition & Taint Invariant Interception
    # -------------------------------------------------------------------------

    def verify_tool_call(
        self,
        tool_call: ToolCall,
        agent_id: str = "agent-runtime",
        pre_conditions: Optional[List[InvariantRule]] = None,
    ) -> VerificationProof:
        """
        Intercept and verify a tool invocation before execution.
        Evaluates preconditions, monitors taint level, and verifies circuit state.
        """
        violations: List[Dict[str, Any]] = []
        verdict = ActionVerdict.ALLOW

        # 1. Circuit breaker gate
        if self.circuit_breaker.state == CircuitBreakerState.TRIPPED:
            violations.append({
                "type": ViolationType.CIRCUIT_TRIPPED.value,
                "message": f"Execution halted: Circuit breaker is TRIPPED ({self.circuit_breaker.trip_reason})",
            })
            verdict = ActionVerdict.BLOCK

        # 2. Agent quarantine check
        if self.firewall.is_agent_quarantined(agent_id):
            violations.append({
                "type": ViolationType.HALLUCINATION_PROPAGATION.value,
                "message": f"Agent '{agent_id}' is quarantined due to epistemic violations",
            })
            verdict = ActionVerdict.BLOCK

        # 3. Taint tracking on arguments
        taint_level = self.taint_tracker.current_level
        for k, v in tool_call.arguments.items():
            if isinstance(v, str):
                canary = self.taint_tracker.detect_canary_leak(v)
                if canary:
                    violations.append({
                        "type": ViolationType.CANARY_EXFILTRATION.value,
                        "token_id": canary.token_id,
                        "param": k,
                    })
                    verdict = ActionVerdict.BLOCK
                    self.circuit_breaker.trip(f"Canary exfiltration detected in argument '{k}'")

        # 4. AST Precondition evaluation
        if pre_conditions and verdict == ActionVerdict.ALLOW:
            context = {"args": tool_call.arguments, "metadata": tool_call.context_metadata}
            for rule in pre_conditions:
                try:
                    passed = self.ast_evaluator.evaluate(rule.condition_expr, context)
                    if not passed:
                        violations.append({
                            "type": ViolationType.AST_INVARIANT_BREACH.value,
                            "rule_id": rule.rule_id,
                            "name": rule.name,
                            "expr": rule.condition_expr,
                        })
                        verdict = ActionVerdict.BLOCK
                except Exception as e:
                    violations.append({
                        "type": ViolationType.AST_INVARIANT_BREACH.value,
                        "rule_id": rule.rule_id,
                        "error": str(e),
                    })
                    verdict = ActionVerdict.BLOCK

        proof = VerificationProof(
            proof_id=f"proof-{uuid.uuid4().hex[:8]}",
            call_id=tool_call.call_id,
            tool_name=tool_call.tool_name,
            verdict=verdict,
            violations=violations,
            taint_level=taint_level,
            circuit_state=self.circuit_breaker.state,
            state_hash="",
            parent_hash="",
            metadata={"agent_id": agent_id, "arguments": tool_call.arguments},
        )
        return self.ledger.append_proof(proof)

    def verify_tool_result(
        self,
        tool_result: ToolResult,
        post_conditions: Optional[List[InvariantRule]] = None,
    ) -> VerificationProof:
        """
        Intercept and verify the output of a tool execution.
        Evaluates postconditions, computes taint join, and records execution proof.
        """
        violations: List[Dict[str, Any]] = []
        verdict = ActionVerdict.ALLOW

        # 1. Inspect output for canary leaks
        if isinstance(tool_result.output, str):
            canary = self.taint_tracker.detect_canary_leak(tool_result.output)
            if canary:
                violations.append({
                    "type": ViolationType.CANARY_EXFILTRATION.value,
                    "token_id": canary.token_id,
                })
                verdict = ActionVerdict.BLOCK

        # 2. Postcondition checks
        if post_conditions and verdict == ActionVerdict.ALLOW:
            context = {"output": tool_result.output, "status": tool_result.status}
            for rule in post_conditions:
                try:
                    passed = self.ast_evaluator.evaluate(rule.condition_expr, context)
                    if not passed:
                        violations.append({
                            "type": ViolationType.POSTCONDITION_FAILED.value,
                            "rule_id": rule.rule_id,
                            "name": rule.name,
                        })
                        verdict = ActionVerdict.BLOCK
                except Exception as e:
                    violations.append({
                        "type": ViolationType.POSTCONDITION_FAILED.value,
                        "rule_id": rule.rule_id,
                        "error": str(e),
                    })
                    verdict = ActionVerdict.BLOCK

        # Update taint level
        self.taint_tracker.join_level(tool_result.taint)

        proof = VerificationProof(
            proof_id=f"proof-{uuid.uuid4().hex[:8]}",
            call_id=tool_result.call_id,
            tool_name=tool_result.tool_name,
            verdict=verdict,
            violations=violations,
            taint_level=self.taint_tracker.current_level,
            circuit_state=self.circuit_breaker.state,
            state_hash="",
            parent_hash="",
            metadata={"status": tool_result.status},
        )
        return self.ledger.append_proof(proof)

    # -------------------------------------------------------------------------
    # Cryptographic Ledger & Audit
    # -------------------------------------------------------------------------

    def audit_ledger(self) -> Tuple[bool, Optional[str]]:
        """Verify complete SHA-256 hash-chain integrity of the verification ledger."""
        return self.ledger.verify_chain_integrity()

    def get_merkle_root(self) -> str:
        """Compute the cryptographic Merkle root of all verification proofs."""
        return self.ledger.compute_merkle_root()

    def export_summary(self) -> Dict[str, Any]:
        """Return executive summary of engine state."""
        return {
            "name": self.name,
            "circuit_breaker": self.circuit_breaker.state.value,
            "active_beliefs_count": len(self.graph.get_active_beliefs()),
            "total_propositions": self.graph.count(),
            "hallucination_alerts_count": len(self.firewall.alerts),
            "proofs_count": len(self.ledger.proofs),
            "merkle_root": self.get_merkle_root(),
        }
