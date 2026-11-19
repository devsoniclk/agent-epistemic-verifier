"""Unit tests for agent_epistemic_verifier.hallucination_firewall."""

import pytest
from agent_epistemic_verifier.circuit_breaker import CircuitBreaker, CircuitBreakerState
from agent_epistemic_verifier.epistemic_graph import EpistemicGraph
from agent_epistemic_verifier.hallucination_firewall import HallucinationFirewall
from agent_epistemic_verifier.modal_validator import ModalTruthValidator
from agent_epistemic_verifier.types import (
    ActionVerdict,
    EpistemicStatus,
    KripkeWorld,
    Proposition,
)


def test_firewall_allows_sound_claim():
    g = EpistemicGraph()
    cb = CircuitBreaker()
    fw = HallucinationFirewall(graph=g, circuit_breaker=cb)

    prop = Proposition(prop_id="p1", statement="Kubernetes pod is Running")
    verdict, alert = fw.inspect_claim(prop, agent_id="agent-1")

    assert verdict == ActionVerdict.ALLOW
    assert alert is None
    assert prop.status == EpistemicStatus.ACCEPTED


def test_firewall_quarantines_missing_premise():
    g = EpistemicGraph()
    fw = HallucinationFirewall(graph=g)

    # Claim depends on fabricated / ungrounded premise
    prop = Proposition(
        prop_id="p2",
        statement="Payment approved by user",
        premise_ids=["fabricated_user_signature"],
    )
    verdict, alert = fw.inspect_claim(prop, agent_id="agent-rogue")

    assert verdict == ActionVerdict.QUARANTINE
    assert alert is not None
    assert "Grounding failure" in alert.reason
    assert prop.status == EpistemicStatus.QUARANTINED


def test_firewall_quarantines_direct_contradiction():
    g = EpistemicGraph()
    fw = HallucinationFirewall(graph=g)

    # Established fact
    p_true = Proposition(prop_id="p_true", statement="Host interface is 192.168.1.1", entrenchment=0.9)
    g.add_proposition(p_true)

    # Contradicting claim with lower entrenchment
    p_false = Proposition(
        prop_id="p_false",
        statement="Host interface is not 192.168.1.1",
        entrenchment=0.4,
        negation_id="p_true",
    )
    g.link_negations("p_true", "p_false")

    verdict, alert = fw.inspect_claim(p_false, agent_id="agent-2")
    assert verdict == ActionVerdict.QUARANTINE
    assert alert is not None
    assert "Direct contradiction" in alert.reason


def test_agent_quarantine_and_circuit_breaker_trip():
    g = EpistemicGraph()
    cb = CircuitBreaker()
    fw = HallucinationFirewall(graph=g, circuit_breaker=cb, max_quarantine_threshold=2)

    # 1st violation
    p1 = Proposition(prop_id="p1", statement="Contradiction 1", premise_ids=["missing_1"])
    fw.inspect_claim(p1, agent_id="agent-buggy")
    assert cb.state == CircuitBreakerState.ARMED

    # 2nd violation: hits threshold, trips circuit breaker!
    p2 = Proposition(prop_id="p2", statement="Contradiction 2", premise_ids=["missing_2"])
    fw.inspect_claim(p2, agent_id="agent-buggy")

    assert fw.is_agent_quarantined("agent-buggy") is True
    assert cb.state == CircuitBreakerState.TRIPPED

    # 3rd claim by quarantined agent is immediately BLOCKED
    p3 = Proposition(prop_id="p3", statement="Another claim")
    verdict, alert = fw.inspect_claim(p3, agent_id="agent-buggy")
    assert verdict == ActionVerdict.BLOCK
