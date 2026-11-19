"""
Directed Acyclic Epistemic Graph for AI Swarm Proposition & Evidence Maintenance.
Maintains dependency chains, confidence propagation, cycle detection, and invalidation cascades.
"""

from __future__ import annotations

import collections
import hashlib
import time
from typing import Any, Dict, List, Optional, Set, Tuple

from agent_epistemic_verifier.types import (
    EpistemicStatus,
    EvidenceNode,
    EvidenceType,
    Proposition,
)


class EpistemicCycleError(Exception):
    """Raised when an added premise introduces a circular dependency in the epistemic graph."""
    pass


class MissingPremiseError(Exception):
    """Raised when a proposition depends on a non-existent premise."""
    pass


class EpistemicGraph:
    """
    Epistemic Dependency Graph tracking propositions, grounding evidence,
    probabilistic confidence propagation, and causal invalidation cascades.
    """

    def __init__(self) -> None:
        self._propositions: Dict[str, Proposition] = {}
        self._evidence: Dict[str, EvidenceNode] = {}
        # Adjacency: premise_id -> set of dependent prop_ids
        self._forward_deps: Dict[str, Set[str]] = collections.defaultdict(set)
        # Reverse: prop_id -> set of premise_ids
        self._reverse_deps: Dict[str, Set[str]] = collections.defaultdict(set)
        # Statement lookup: normalized statement -> prop_id
        self._statement_index: Dict[str, str] = {}
        # Negation index: prop_id <-> negation_prop_id
        self._negation_index: Dict[str, str] = {}

    def add_evidence(self, evidence: EvidenceNode) -> str:
        """Register an empirical evidence node or grounding attestation."""
        self._evidence[evidence.evidence_id] = evidence
        return evidence.evidence_id

    def get_evidence(self, evidence_id: str) -> Optional[EvidenceNode]:
        """Retrieve an evidence node by ID."""
        return self._evidence.get(evidence_id)

    def _normalize_statement(self, statement: str) -> str:
        return " ".join(statement.strip().lower().split())

    def add_proposition(
        self,
        proposition: Proposition,
        allow_overwrite: bool = False,
    ) -> str:
        """
        Add a proposition to the epistemic graph with strict cycle detection
        and dependency grounding verification.
        """
        prop_id = proposition.prop_id

        if not allow_overwrite and prop_id in self._propositions:
            return prop_id

        # Validate that all declared premises exist
        for pid in proposition.premise_ids:
            if pid not in self._propositions and pid != prop_id:
                raise MissingPremiseError(f"Premise '{pid}' not found in epistemic graph")

        # Detect potential dependency cycles
        if self.detect_cycle(prop_id, proposition.premise_ids):
            raise EpistemicCycleError(
                f"Adding proposition '{prop_id}' creates a circular premise loop"
            )

        # Compute propagated confidence based on premise confidence
        effective_confidence = proposition.confidence
        if proposition.premise_ids:
            premise_confs = [
                self._propositions[pid].confidence
                for pid in proposition.premise_ids
                if pid in self._propositions
            ]
            if premise_confs:
                effective_confidence = min(effective_confidence, min(premise_confs))
        proposition.confidence = round(effective_confidence, 4)

        # Store proposition
        self._propositions[prop_id] = proposition
        norm_stmt = self._normalize_statement(proposition.statement)
        self._statement_index[norm_stmt] = prop_id

        # Update dependency mappings
        for pid in proposition.premise_ids:
            self._forward_deps[pid].add(prop_id)
            self._reverse_deps[prop_id].add(pid)

        # Update negation linkages
        if proposition.negation_id:
            self.link_negations(prop_id, proposition.negation_id)

        return prop_id

    def link_negations(self, prop_a_id: str, prop_b_id: str) -> None:
        """Explicitly declare two propositions as mutual logical negations (A == ¬B)."""
        self._negation_index[prop_a_id] = prop_b_id
        self._negation_index[prop_b_id] = prop_a_id
        if prop_a_id in self._propositions:
            self._propositions[prop_a_id].negation_id = prop_b_id
        if prop_b_id in self._propositions:
            self._propositions[prop_b_id].negation_id = prop_a_id

    def get_proposition(self, prop_id: str) -> Optional[Proposition]:
        """Fetch proposition by ID."""
        return self._propositions.get(prop_id)

    def find_by_statement(self, statement: str) -> Optional[Proposition]:
        """Lookup proposition by text statement."""
        norm_stmt = self._normalize_statement(statement)
        prop_id = self._statement_index.get(norm_stmt)
        return self._propositions.get(prop_id) if prop_id else None

    def get_premises(self, prop_id: str) -> List[Proposition]:
        """Return direct premises for the given proposition."""
        if prop_id not in self._reverse_deps:
            return []
        return [
            self._propositions[pid]
            for pid in self._reverse_deps[prop_id]
            if pid in self._propositions
        ]

    def get_all_premises(self, prop_id: str) -> Set[str]:
        """Return all transitive upstream premise IDs using breadth-first traversal."""
        visited: Set[str] = set()
        queue = collections.deque(self._reverse_deps.get(prop_id, []))
        while queue:
            curr = queue.popleft()
            if curr not in visited:
                visited.add(curr)
                queue.extend(self._reverse_deps.get(curr, []))
        return visited

    def get_dependents(self, prop_id: str) -> Set[str]:
        """Return all transitive downstream dependent proposition IDs."""
        visited: Set[str] = set()
        queue = collections.deque(self._forward_deps.get(prop_id, []))
        while queue:
            curr = queue.popleft()
            if curr not in visited:
                visited.add(curr)
                queue.extend(self._forward_deps.get(curr, []))
        return visited

    def detect_cycle(self, target_id: str, proposed_premise_ids: List[str]) -> bool:
        """
        Check if making target_id depend on proposed_premise_ids would introduce a cycle.
        Returns True if target_id is already an upstream premise of any proposed premise.
        """
        for pid in proposed_premise_ids:
            if pid == target_id:
                return True
            # If target_id is reachable upstream from pid, adding pid -> target creates a cycle
            upstream_from_pid = self.get_all_premises(pid)
            if target_id in upstream_from_pid:
                return True
        return False

    def invalidate_cascade(
        self,
        prop_id: str,
        reason: str = "Grounding premise retracted or disproven",
    ) -> List[str]:
        """
        Invalidate a proposition and automatically cascade rejection through
        all downstream reasoning chains that depended on it.
        Returns the list of all newly invalidated proposition IDs.
        """
        invalidated: List[str] = []
        if prop_id in self._propositions:
            target = self._propositions[prop_id]
            target.status = EpistemicStatus.REJECTED
            target.metadata["invalidation_reason"] = reason
            target.metadata["invalidated_at"] = time.time()
            invalidated.append(prop_id)

        dependents = self.get_dependents(prop_id)
        for dep_id in dependents:
            dep = self._propositions.get(dep_id)
            if dep and dep.status != EpistemicStatus.REJECTED:
                dep.status = EpistemicStatus.CONTRADICTORY
                dep.metadata["invalidation_reason"] = f"Cascade failure: dependent on invalidated premise '{prop_id}'"
                dep.metadata["invalidated_at"] = time.time()
                invalidated.append(dep_id)

        return invalidated

    def find_contradictions(self, proposition: Proposition) -> List[Proposition]:
        """
        Find existing propositions in the graph that directly contradict the candidate proposition.
        """
        contradictions: List[Proposition] = []
        seen_ids: Set[str] = set()

        # 1. Check explicit negation link
        neg_id = self._negation_index.get(proposition.prop_id) or proposition.negation_id
        if neg_id and neg_id in self._propositions:
            neg_prop = self._propositions[neg_id]
            if neg_prop.status == EpistemicStatus.ACCEPTED and neg_prop.prop_id not in seen_ids:
                contradictions.append(neg_prop)
                seen_ids.add(neg_prop.prop_id)

        # 2. Check textual negation patterns (e.g., "is X" vs "is not X")
        norm = self._normalize_statement(proposition.statement)
        neg_norm = None
        if norm.startswith("not "):
            neg_norm = norm[4:].strip()
        elif " is not " in norm:
            neg_norm = norm.replace(" is not ", " is ")
        elif " is " in norm:
            neg_norm = norm.replace(" is ", " is not ")

        if neg_norm and neg_norm in self._statement_index:
            candidate_id = self._statement_index[neg_norm]
            cand = self._propositions.get(candidate_id)
            if cand and cand.status == EpistemicStatus.ACCEPTED and cand.prop_id != proposition.prop_id and cand.prop_id not in seen_ids:
                contradictions.append(cand)
                seen_ids.add(cand.prop_id)

        return contradictions

    def get_active_beliefs(self) -> List[Proposition]:
        """Return all currently accepted propositions."""
        return [p for p in self._propositions.values() if p.status == EpistemicStatus.ACCEPTED]

    def count(self) -> int:
        """Total propositions tracked."""
        return len(self._propositions)

    def export_dot(self) -> str:
        """Export graph to Graphviz DOT format for visual analysis."""
        lines = ["digraph EpistemicGraph {", '  rankdir="LR";', "  node [shape=box, style=rounded];"]
        for p in self._propositions.values():
            color = "green" if p.status == EpistemicStatus.ACCEPTED else "red"
            label = f"{p.prop_id}\\n{p.statement[:30]}\\nconf={p.confidence:.2f}"
            lines.append(f'  "{p.prop_id}" [label="{label}", color="{color}"];')

        for src, dsts in self._forward_deps.items():
            for dst in dsts:
                lines.append(f'  "{src}" -> "{dst}";')

        lines.append("}")
        return "\n".join(lines)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize graph state to dictionary."""
        return {
            "propositions": {pid: p.to_dict() for pid, p in self._propositions.items()},
            "evidence": {eid: e.to_dict() for eid, e in self._evidence.items()},
            "forward_deps": {pid: list(deps) for pid, deps in self._forward_deps.items()},
            "reverse_deps": {pid: list(deps) for pid, deps in self._reverse_deps.items()},
            "negations": dict(self._negation_index),
        }
