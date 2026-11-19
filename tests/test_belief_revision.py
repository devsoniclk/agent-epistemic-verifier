"""Unit tests for agent_epistemic_verifier.belief_revision."""

import pytest
from agent_epistemic_verifier.belief_revision import BeliefRevisionEngine
from agent_epistemic_verifier.epistemic_graph import EpistemicGraph
from agent_epistemic_verifier.types import (
    EpistemicStatus,
    Proposition,
    RevisionOperation,
)


def test_agm_expansion():
    g = EpistemicGraph()
    engine = BeliefRevisionEngine(g)

    p1 = Proposition(prop_id="p1", statement="Sensor value is 42", confidence=0.9)
    res = engine.expand(p1)

    assert res.operation == RevisionOperation.EXPANSION
    assert res.target_prop_id == "p1"
    assert res.agm_compliant is True
    assert g.get_proposition("p1").status == EpistemicStatus.ACCEPTED


def test_agm_contraction():
    g = EpistemicGraph()
    engine = BeliefRevisionEngine(g)

    p1 = Proposition(prop_id="p1", statement="Server is healthy")
    p2 = Proposition(prop_id="p2", statement="Accepting user traffic", premise_ids=["p1"])
    engine.expand(p1)
    engine.expand(p2)

    assert len(g.get_active_beliefs()) == 2

    # Contract p1
    res = engine.contract("p1", reason="Maintenance mode")
    assert res.operation == RevisionOperation.CONTRACTION
    assert "p1" in res.retracted_prop_ids
    assert "p2" in res.retracted_prop_ids
    assert len(g.get_active_beliefs()) == 0


def test_agm_revision_levi_identity():
    g = EpistemicGraph()
    engine = BeliefRevisionEngine(g)

    # Initial belief: "Port 80 is open" with moderate entrenchment
    p1 = Proposition(prop_id="p1", statement="Port 80 is open", entrenchment=0.5)
    g.add_proposition(p1)

    # Contradicting belief: "Port 80 is not open" with higher entrenchment (direct probe)
    p2 = Proposition(prop_id="p2", statement="Port 80 is not open", entrenchment=0.9, negation_id="p1")
    g.link_negations("p1", "p2")

    res = engine.revise(p2)

    assert res.operation == RevisionOperation.REVISION
    assert res.agm_compliant is True
    assert "p1" in res.retracted_prop_ids
    assert "p2" in res.added_prop_ids
    assert g.get_proposition("p1").status == EpistemicStatus.REJECTED
    assert g.get_proposition("p2").status == EpistemicStatus.ACCEPTED


def test_agm_revision_rejected_when_conflicting_higher_entrenchment():
    g = EpistemicGraph()
    engine = BeliefRevisionEngine(g)

    # Immutable Axiom: "Consensus threshold is 67%" with entrenchment 1.0
    axiom = Proposition(prop_id="axiom1", statement="Consensus threshold is 67%", entrenchment=1.0)
    g.add_proposition(axiom)

    # Malicious or hallucinated claim: "Consensus threshold is not 67%" with entrenchment 0.3
    claim = Proposition(prop_id="claim1", statement="Consensus threshold is not 67%", entrenchment=0.3, negation_id="axiom1")
    g.link_negations("axiom1", "claim1")

    res = engine.revise(claim)

    assert res.agm_compliant is False
    assert len(res.retracted_prop_ids) == 0
    assert g.get_proposition("axiom1").status == EpistemicStatus.ACCEPTED
    assert g.get_proposition("claim1").status == EpistemicStatus.REJECTED


def test_formal_agm_postulates_verification():
    g = EpistemicGraph()
    engine = BeliefRevisionEngine(g)

    p1 = Proposition(prop_id="p1", statement="Database read replica exists", entrenchment=0.4)
    g.add_proposition(p1)

    p2 = Proposition(prop_id="p2", statement="Database read replica does not exist", entrenchment=0.8, negation_id="p1")
    g.link_negations("p1", "p2")

    postulates = engine.verify_agm_postulates([p1], p2)

    assert postulates["success"] is True
    assert postulates["consistency"] is True
    assert postulates["inclusion"] is True
