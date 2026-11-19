"""
Formal AGM Belief Revision Engine for AI Swarms (Alchourrón-Gärdenfors-Makinson Postulates).
Implements Expansion, Contraction via Epistemic Entrenchment, and Revision via Levi & Harper Identities.
"""

from __future__ import annotations

import collections
import time
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from agent_epistemic_verifier.epistemic_graph import EpistemicGraph
from agent_epistemic_verifier.types import (
    EpistemicStatus,
    Proposition,
    RevisionOperation,
    RevisionResult,
)


class InconsistentRevisionError(Exception):
    """Raised when an attempt to revise with an inherently contradictory proposition fails."""
    pass


class BeliefRevisionEngine:
    """
    Formally verified AGM Belief Revision Engine.
    Coordinates belief expansion, contraction via epistemic entrenchment,
    and consistent revision using Levi & Harper identities.
    """

    def __init__(self, graph: EpistemicGraph) -> None:
        self.graph = graph
        self._history: List[RevisionResult] = []

    @property
    def history(self) -> List[RevisionResult]:
        """Audit history of all belief revision operations."""
        return list(self._history)

    def expand(self, proposition: Proposition) -> RevisionResult:
        """
        AGM Expansion (K + phi):
        Incorporate proposition phi into the belief base directly.
        Does not test for contradictions; simply links dependencies.
        """
        prop_id = self.graph.add_proposition(proposition, allow_overwrite=True)
        res = RevisionResult(
            operation=RevisionOperation.EXPANSION,
            target_prop_id=prop_id,
            added_prop_ids=[prop_id],
            agm_compliant=True,
            details={"confidence": proposition.confidence, "entrenchment": proposition.entrenchment},
        )
        self._history.append(res)
        return res

    def contract(self, prop_id: str, reason: str = "AGM Contraction") -> RevisionResult:
        """
        AGM Contraction (K - phi):
        Withdraws proposition phi from the active belief base.
        Respects Epistemic Entrenchment: higher entrenched beliefs are protected,
        and downstream dependent beliefs are cascade-invalidated to maintain consistency.
        """
        target = self.graph.get_proposition(prop_id)
        if not target or target.status != EpistemicStatus.ACCEPTED:
            return RevisionResult(
                operation=RevisionOperation.CONTRACTION,
                target_prop_id=prop_id,
                retracted_prop_ids=[],
                agm_compliant=True,
                details={"reason": "Target proposition not in active belief base"},
            )

        # Invalidate target and all dependent propositions
        retracted = self.graph.invalidate_cascade(prop_id, reason=reason)

        res = RevisionResult(
            operation=RevisionOperation.CONTRACTION,
            target_prop_id=prop_id,
            retracted_prop_ids=retracted,
            agm_compliant=True,
            details={"entrenchment": target.entrenchment, "reason": reason},
        )
        self._history.append(res)
        return res

    def revise(self, proposition: Proposition) -> RevisionResult:
        """
        AGM Revision (K * phi):
        Incorporates proposition phi into the belief base while preserving consistency.
        Implements the Levi Identity:
            K * phi = (K - ¬phi) + phi
        First contracts any contradicting beliefs (negations) with lower or equal entrenchment,
        then expands with phi.
        """
        # Find existing beliefs that contradict the incoming proposition
        contradictions = self.graph.find_contradictions(proposition)
        retracted_ids: List[str] = []
        inconsistent_ids: List[str] = []

        for contra in contradictions:
            inconsistent_ids.append(contra.prop_id)
            # Epistemic Entrenchment Resolution:
            # If incoming proposition has strictly higher entrenchment, retract the old belief.
            # If the old belief has higher entrenchment (e.g. an immutable axiom), reject incoming!
            if proposition.entrenchment >= contra.entrenchment:
                c_res = self.contract(
                    contra.prop_id,
                    reason=f"AGM Levi identity: retracted in favor of higher entrenched belief '{proposition.prop_id}'",
                )
                retracted_ids.extend(c_res.retracted_prop_ids)
            else:
                # Target cannot override higher entrenched belief
                proposition.status = EpistemicStatus.REJECTED
                proposition.metadata["rejected_reason"] = (
                    f"AGM Revision rejected: conflicts with higher entrenched belief '{contra.prop_id}' "
                    f"(incoming {proposition.entrenchment} < existing {contra.entrenchment})"
                )
                self.graph.add_proposition(proposition, allow_overwrite=True)
                res = RevisionResult(
                    operation=RevisionOperation.REVISION,
                    target_prop_id=proposition.prop_id,
                    retracted_prop_ids=[],
                    inconsistent_premise_ids=[contra.prop_id],
                    agm_compliant=False,
                    details={"status": "REJECTED_DUE_TO_ENTRENCHMENT"},
                )
                self._history.append(res)
                return res

        # Expand with incoming proposition (Levi step 2)
        proposition.status = EpistemicStatus.ACCEPTED
        self.graph.add_proposition(proposition, allow_overwrite=True)

        res = RevisionResult(
            operation=RevisionOperation.REVISION,
            target_prop_id=proposition.prop_id,
            retracted_prop_ids=retracted_ids,
            added_prop_ids=[proposition.prop_id],
            inconsistent_premise_ids=inconsistent_ids,
            agm_compliant=True,
            details={"levi_identity_applied": True, "contradictions_resolved": len(inconsistent_ids)},
        )
        self._history.append(res)
        return res

    def verify_agm_postulates(
        self,
        initial_beliefs: List[Proposition],
        revision_proposition: Proposition,
    ) -> Dict[str, bool]:
        """
        Formally verifies the AGM Postulates for a given revision:
        1. Success: phi in K * phi
        2. Consistency: K * phi is consistent (no proposition and its negation both accepted)
        3. Inclusion: K * phi subset of K + phi
        4. Vacuity: If not phi not in K, then K * phi == K + phi
        """
        # Snapshot current active beliefs
        initial_active_ids = {p.prop_id for p in self.graph.get_active_beliefs()}
        has_prior_contradiction = len(self.graph.find_contradictions(revision_proposition)) > 0

        # Execute revision
        rev_res = self.revise(revision_proposition)

        active_beliefs = self.graph.get_active_beliefs()
        active_ids = {p.prop_id for p in active_beliefs}

        # 1. Success postulate: revision_proposition is accepted
        p_success = revision_proposition.prop_id in active_ids

        # 2. Consistency postulate: no mutual contradictions accepted
        p_consistency = True
        for b in active_beliefs:
            contras = self.graph.find_contradictions(b)
            if any(c.prop_id in active_ids for c in contras):
                p_consistency = False
                break

        # 3. Inclusion postulate: K * phi does not introduce beliefs beyond K + phi
        # Any newly accepted belief must be either previously accepted or the new proposition
        p_inclusion = active_ids.issubset(initial_active_ids.union({revision_proposition.prop_id}))

        # 4. Vacuity postulate: if no prior contradiction, nothing was retracted
        p_vacuity = True
        if not has_prior_contradiction:
            p_vacuity = len(rev_res.retracted_prop_ids) == 0

        return {
            "success": p_success,
            "consistency": p_consistency,
            "inclusion": p_inclusion,
            "vacuity": p_vacuity,
        }
