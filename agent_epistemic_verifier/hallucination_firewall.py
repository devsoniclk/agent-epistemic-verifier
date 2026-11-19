"""
Real-Time Hallucination Firewall & Premise Quarantine Interceptor for AI Swarms.
Intercepts agent reasoning traces, catches contradictory premises, and stops epistemic cascade failures.
"""

from __future__ import annotations

import time
import uuid
from typing import Any, Dict, List, Optional, Set, Tuple

from agent_epistemic_verifier.circuit_breaker import CircuitBreaker
from agent_epistemic_verifier.epistemic_graph import EpistemicGraph
from agent_epistemic_verifier.modal_validator import ModalTruthValidator
from agent_epistemic_verifier.types import (
    ActionVerdict,
    EpistemicStatus,
    HallucinationAlert,
    Proposition,
    ToolCall,
    ViolationType,
)


class HallucinationFirewall:
    """
    Runtime hallucination firewall intercepting proposition assertions and tool interactions.
    Enforces strict epistemic grounding, quarantines contradictory claims,
    and isolates corrupted agent reasoning contexts.
    """

    def __init__(
        self,
        graph: EpistemicGraph,
        modal_validator: Optional[ModalTruthValidator] = None,
        circuit_breaker: Optional[CircuitBreaker] = None,
        max_quarantine_threshold: int = 3,
    ) -> None:
        self.graph = graph
        self.modal_validator = modal_validator or ModalTruthValidator()
        self.circuit_breaker = circuit_breaker or CircuitBreaker()
        self.max_quarantine_threshold = max_quarantine_threshold
        self._alerts: List[HallucinationAlert] = []
        self._quarantined_agents: Set[str] = set()

    @property
    def alerts(self) -> List[HallucinationAlert]:
        """Audit log of all detected hallucination alerts."""
        return list(self._alerts)

    def is_agent_quarantined(self, agent_id: str) -> bool:
        """Check if an agent is currently quarantined due to excessive hallucinations."""
        return agent_id in self._quarantined_agents

    def inspect_claim(
        self,
        proposition: Proposition,
        agent_id: str,
        current_world_id: Optional[str] = None,
    ) -> Tuple[ActionVerdict, Optional[HallucinationAlert]]:
        """
        Evaluate a candidate proposition asserted by an agent.
        Returns (ALLOW, None) if sound, or (QUARANTINE/BLOCK, Alert) if hallucination detected.
        """
        # 1. Check if agent is already quarantined
        if self.is_agent_quarantined(agent_id):
            alert = HallucinationAlert(
                alert_id=f"alert-{uuid.uuid4().hex[:8]}",
                agent_id=agent_id,
                proposition_id=proposition.prop_id,
                reason=f"Agent '{agent_id}' is quarantined due to prior epistemic breaches",
                severity="CRITICAL",
                quarantined=True,
            )
            self._alerts.append(alert)
            return ActionVerdict.BLOCK, alert

        # 2. Check for missing or invalidated premises (Epistemic Grounding Failure)
        for pid in proposition.premise_ids:
            prem = self.graph.get_proposition(pid)
            if not prem:
                alert = HallucinationAlert(
                    alert_id=f"alert-{uuid.uuid4().hex[:8]}",
                    agent_id=agent_id,
                    proposition_id=proposition.prop_id,
                    reason=f"Grounding failure: claimed premise '{pid}' does not exist in epistemic graph",
                    severity="HIGH",
                    quarantined=True,
                )
                self._handle_alert(alert, proposition)
                return ActionVerdict.QUARANTINE, alert

            if prem.status in (EpistemicStatus.REJECTED, EpistemicStatus.CONTRADICTORY, EpistemicStatus.QUARANTINED):
                alert = HallucinationAlert(
                    alert_id=f"alert-{uuid.uuid4().hex[:8]}",
                    agent_id=agent_id,
                    proposition_id=proposition.prop_id,
                    conflicting_prop_id=pid,
                    reason=f"Cascade containment: premise '{pid}' is invalidated ({prem.status.value})",
                    severity="HIGH",
                    quarantined=True,
                )
                self._handle_alert(alert, proposition)
                return ActionVerdict.QUARANTINE, alert

        # 3. Check for Direct Contradictions against Accepted Beliefs
        contradictions = self.graph.find_contradictions(proposition)
        if contradictions:
            conflict = contradictions[0]
            # If conflict is higher or equal entrenchment, incoming is a hallucination/contradiction
            if conflict.entrenchment >= proposition.entrenchment:
                alert = HallucinationAlert(
                    alert_id=f"alert-{uuid.uuid4().hex[:8]}",
                    agent_id=agent_id,
                    proposition_id=proposition.prop_id,
                    conflicting_prop_id=conflict.prop_id,
                    reason=(
                        f"Direct contradiction with established belief '{conflict.prop_id}' "
                        f"('{conflict.statement}'). Entrenchment {conflict.entrenchment} >= {proposition.entrenchment}"
                    ),
                    severity="CRITICAL",
                    quarantined=True,
                )
                self._handle_alert(alert, proposition)
                return ActionVerdict.QUARANTINE, alert

        # 4. Modal Truth Check (if world specified)
        if current_world_id and current_world_id in self.modal_validator.frame.worlds:
            # If agent asserts absolute certainty (confidence == 1.0), verify Box_i holds
            if proposition.confidence >= 0.99:
                knows = self.modal_validator.agent_knows(agent_id, proposition.prop_id, current_world_id)
                if not knows:
                    alert = HallucinationAlert(
                        alert_id=f"alert-{uuid.uuid4().hex[:8]}",
                        agent_id=agent_id,
                        proposition_id=proposition.prop_id,
                        reason=f"Epistemic overconfidence: agent asserts knowledge (conf=1.0) but Box_{agent_id} does not hold in world '{current_world_id}'",
                        severity="MEDIUM",
                        quarantined=False,
                    )
                    self._handle_alert(alert, proposition)
                    # Non-fatal warning or audit, can reduce confidence
                    proposition.confidence = 0.5

        # All gates passed: claim is verified
        proposition.status = EpistemicStatus.ACCEPTED
        return ActionVerdict.ALLOW, None

    def _handle_alert(self, alert: HallucinationAlert, proposition: Proposition) -> None:
        """Record alert, quarantine proposition, and track agent violations."""
        self._alerts.append(alert)
        proposition.status = EpistemicStatus.QUARANTINED
        proposition.metadata["quarantine_alert"] = alert.to_dict()

        # Count total alerts for this agent
        agent_alert_count = sum(1 for a in self._alerts if a.agent_id == alert.agent_id)
        if agent_alert_count >= self.max_quarantine_threshold:
            self._quarantined_agents.add(alert.agent_id)
            # Trip the circuit breaker
            self.circuit_breaker.trip(
                reason=f"Agent '{alert.agent_id}' exceeded hallucination quarantine threshold ({agent_alert_count})",
                metadata={"agent_id": alert.agent_id, "alert_id": alert.alert_id},
            )

    def reset_agent(self, agent_id: str) -> None:
        """Manually clear agent quarantine after diagnostic recovery."""
        if agent_id in self._quarantined_agents:
            self._quarantined_agents.remove(agent_id)
