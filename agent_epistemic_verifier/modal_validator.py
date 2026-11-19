"""
Modal Epistemic Logic Validator under Kripke Semantics (S5 System).
Evaluates multi-agent knowledge (Box), epistemic possibility (Diamond),
and group common knowledge (C_G) across possible worlds.
"""

from __future__ import annotations

import collections
from typing import Any, Dict, List, Optional, Set, Tuple

from agent_epistemic_verifier.types import (
    KripkeFrame,
    KripkeWorld,
    ModalOperator,
)


class InvalidKripkeFrameError(Exception):
    """Raised when an accessibility relation violates S5 equivalence constraints."""
    pass


class ModalTruthValidator:
    """
    Formal Kripke S5 Epistemic Frame Validator.
    Verifies multi-agent knowledge properties, positive/negative introspection,
    and distributed common knowledge across swarms.
    """

    def __init__(self, frame: Optional[KripkeFrame] = None) -> None:
        self.frame = frame or KripkeFrame()

    def add_world(self, world: KripkeWorld) -> None:
        """Register a possible epistemic world with propositional valuation."""
        self.frame.worlds[world.world_id] = world

    def add_accessibility(
        self,
        agent_id: str,
        world_from: str,
        world_to: str,
        enforce_s5: bool = True,
    ) -> None:
        """
        Add an epistemic accessibility relation (w_from, w_to) in R_agent.
        If enforce_s5 is True, automatically preserves reflexivity, symmetry, and transitivity.
        """
        if world_from not in self.frame.worlds or world_to not in self.frame.worlds:
            raise KeyError("Both worlds must exist in frame prior to accessibility registration")

        if agent_id not in self.frame.relations:
            self.frame.relations[agent_id] = collections.defaultdict(set)

        self.frame.relations[agent_id][world_from].add(world_to)

        if enforce_s5:
            # Reflexivity
            self.frame.relations[agent_id][world_from].add(world_from)
            self.frame.relations[agent_id][world_to].add(world_to)
            # Symmetry
            self.frame.relations[agent_id][world_to].add(world_from)
            # Transitivity closure
            self._close_transitivity(agent_id)

    def _close_transitivity(self, agent_id: str) -> None:
        """Compute transitive closure of accessibility relations for agent."""
        rel = self.frame.relations[agent_id]
        changed = True
        while changed:
            changed = False
            for w1 in list(rel.keys()):
                for w2 in list(rel[w1]):
                    for w3 in list(rel.get(w2, set())):
                        if w3 not in rel[w1]:
                            rel[w1].add(w3)
                            changed = True

    def get_accessible_worlds(self, agent_id: str, current_world_id: str) -> Set[str]:
        """Return the epistemic information partition (accessible worlds) for an agent."""
        if agent_id not in self.frame.relations:
            # Default S5: agent considers only the current world accessible
            return {current_world_id}
        return set(self.frame.relations[agent_id].get(current_world_id, {current_world_id}))

    def check_truth_in_world(self, prop_id: str, world_id: str) -> bool:
        """Check whether proposition holds in a specific possible world."""
        world = self.frame.worlds.get(world_id)
        if not world:
            return False
        return world.valuation.get(prop_id, False)

    def agent_knows(self, agent_id: str, prop_id: str, current_world_id: str) -> bool:
        """
        Evaluate Box_i phi (Agent i knows phi):
        True iff phi is true in all worlds accessible to agent i from current world.
        """
        accessible = self.get_accessible_worlds(agent_id, current_world_id)
        if not accessible:
            return False
        return all(self.check_truth_in_world(prop_id, wid) for wid in accessible)

    def agent_considers_possible(self, agent_id: str, prop_id: str, current_world_id: str) -> bool:
        """
        Evaluate Diamond_i phi (Agent i considers phi epistemically possible):
        True iff phi is true in at least one accessible world.
        """
        accessible = self.get_accessible_worlds(agent_id, current_world_id)
        return any(self.check_truth_in_world(prop_id, wid) for wid in accessible)

    def everyone_knows(self, group: List[str], prop_id: str, current_world_id: str) -> bool:
        """
        Evaluate E_G phi (Everyone in group G knows phi):
        True iff for every agent a in G, a knows phi.
        """
        if not group:
            return False
        return all(self.agent_knows(agent_id, prop_id, current_world_id) for agent_id in group)

    def common_knowledge(self, group: List[str], prop_id: str, current_world_id: str) -> bool:
        """
        Evaluate C_G phi (It is common knowledge among group G that phi):
        True iff phi is true in all worlds reachable via any path of relations across group G.
        """
        if not group:
            return False

        # Compute connected component of accessible worlds across all agents in group
        visited: Set[str] = set()
        queue = collections.deque([current_world_id])

        while queue:
            curr = queue.popleft()
            if curr not in visited:
                visited.add(curr)
                for agent_id in group:
                    neighbors = self.get_accessible_worlds(agent_id, curr)
                    for nbr in neighbors:
                        if nbr not in visited:
                            queue.append(nbr)

        # Proposition must hold across all reachable worlds
        return all(self.check_truth_in_world(prop_id, wid) for wid in visited)

    def verify_s5_axioms(self, agent_id: str, prop_id: str, current_world_id: str) -> Dict[str, bool]:
        """
        Formal audit of S5 epistemic axioms for agent and proposition:
        1. Axiom T (Truth): K_i phi -> phi
        2. Axiom 4 (Positive Introspection): K_i phi -> K_i K_i phi
        3. Axiom 5 (Negative Introspection): ~K_i phi -> K_i ~K_i phi
        """
        phi_true = self.check_truth_in_world(prop_id, current_world_id)
        knows_phi = self.agent_knows(agent_id, prop_id, current_world_id)

        # Axiom T: if knows_phi, then phi must be true in the current world
        axiom_t = (not knows_phi) or phi_true

        # Axiom 4: In all accessible worlds w', does the agent know phi in w'?
        accessible = self.get_accessible_worlds(agent_id, current_world_id)
        knows_knows = all(self.agent_knows(agent_id, prop_id, wid) for wid in accessible)
        axiom_4 = (not knows_phi) or knows_knows

        # Axiom 5: If agent does not know phi, then in all accessible worlds, does agent not know phi?
        knows_not_knows = all(not self.agent_knows(agent_id, prop_id, wid) for wid in accessible)
        axiom_5 = knows_phi or knows_not_knows

        return {
            "axiom_t": axiom_t,
            "axiom_4": axiom_4,
            "axiom_5": axiom_5,
            "s5_consistent": axiom_t and axiom_4 and axiom_5,
        }
