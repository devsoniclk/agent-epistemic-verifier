"""Unit tests for agent_epistemic_verifier.epistemic_graph."""

import pytest
from agent_epistemic_verifier.epistemic_graph import (
    EpistemicCycleError,
    EpistemicGraph,
    MissingPremiseError,
)
from agent_epistemic_verifier.types import (
    EpistemicStatus,
    EvidenceNode,
    EvidenceType,
    Proposition,
)


def test_add_proposition_and_premises():
    g = EpistemicGraph()
    p0 = Proposition(prop_id="p0", statement="Network route is available", confidence=0.95)
    g.add_proposition(p0)

    p1 = Proposition(prop_id="p1", statement="Can ping remote host", premise_ids=["p0"], confidence=0.90)
    g.add_proposition(p1)

    assert g.get_proposition("p0") is not None
    assert g.get_proposition("p1") is not None
    assert len(g.get_premises("p1")) == 1
    assert g.get_premises("p1")[0].prop_id == "p0"
    assert "p0" in g.get_all_premises("p1")


def test_missing_premise_raises_error():
    g = EpistemicGraph()
    p = Proposition(prop_id="p1", statement="Dependent fact", premise_ids=["non_existent"])
    with pytest.raises(MissingPremiseError):
        g.add_proposition(p)


def test_cycle_detection():
    g = EpistemicGraph()
    p0 = Proposition(prop_id="p0", statement="Fact A", confidence=1.0)
    g.add_proposition(p0)

    p1 = Proposition(prop_id="p1", statement="Fact B", premise_ids=["p0"], confidence=1.0)
    g.add_proposition(p1)

    # Adding p0 depending on p1 must trigger cycle error
    p0_loop = Proposition(prop_id="p0", statement="Fact A", premise_ids=["p1"], confidence=1.0)
    with pytest.raises(EpistemicCycleError):
        g.add_proposition(p0_loop, allow_overwrite=True)


def test_confidence_propagation():
    g = EpistemicGraph()
    p0 = Proposition(prop_id="p0", statement="Axiomatic measurement", confidence=0.75)
    g.add_proposition(p0)

    # Even if p1 claims 0.99, its grounded premise has 0.75, so propagated confidence <= 0.75
    p1 = Proposition(prop_id="p1", statement="Inferred result", premise_ids=["p0"], confidence=0.99)
    g.add_proposition(p1)

    stored_p1 = g.get_proposition("p1")
    assert stored_p1 is not None
    assert stored_p1.confidence <= 0.75


def test_cascade_invalidation():
    g = EpistemicGraph()
    p0 = Proposition(prop_id="p0", statement="Primary power online")
    p1 = Proposition(prop_id="p1", statement="Subsystem active", premise_ids=["p0"])
    p2 = Proposition(prop_id="p2", statement="Processing telemetry", premise_ids=["p1"])

    g.add_proposition(p0)
    g.add_proposition(p1)
    g.add_proposition(p2)

    assert len(g.get_active_beliefs()) == 3

    # Invalidate root premise p0
    invalidated = g.invalidate_cascade("p0", reason="Power failure")
    assert "p0" in invalidated
    assert "p1" in invalidated
    assert "p2" in invalidated

    assert g.get_proposition("p0").status == EpistemicStatus.REJECTED
    assert g.get_proposition("p1").status == EpistemicStatus.CONTRADICTORY
    assert g.get_proposition("p2").status == EpistemicStatus.CONTRADICTORY
    assert len(g.get_active_beliefs()) == 0


def test_negation_linking_and_contradiction():
    g = EpistemicGraph()
    p1 = Proposition(prop_id="p1", statement="System is secure")
    p2 = Proposition(prop_id="p2", statement="System is not secure")

    g.add_proposition(p1)
    g.link_negations("p1", "p2")

    contradictions = g.find_contradictions(p2)
    assert len(contradictions) == 1
    assert contradictions[0].prop_id == "p1"


def test_export_dot():
    g = EpistemicGraph()
    p0 = Proposition(prop_id="p0", statement="Root fact")
    g.add_proposition(p0)
    dot = g.export_dot()
    assert "digraph EpistemicGraph" in dot
    assert '"p0"' in dot
