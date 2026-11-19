"""Unit tests for agent_epistemic_verifier.modal_validator."""

import pytest
from agent_epistemic_verifier.modal_validator import ModalTruthValidator
from agent_epistemic_verifier.types import KripkeFrame, KripkeWorld


def test_modal_knowledge_box_operator():
    validator = ModalTruthValidator()

    # World w1: p is True, q is True
    # World w2: p is True, q is False
    validator.add_world(KripkeWorld("w1", {"p": True, "q": True}))
    validator.add_world(KripkeWorld("w2", {"p": True, "q": False}))

    # Agent Alice considers w1 and w2 indistinguishable from w1
    validator.add_accessibility("alice", "w1", "w2", enforce_s5=True)

    # Alice knows p (p is True in both w1 and w2)
    assert validator.agent_knows("alice", "p", "w1") is True

    # Alice does NOT know q (q is False in w2)
    assert validator.agent_knows("alice", "q", "w1") is False

    # But Alice considers q possible (q is True in w1)
    assert validator.agent_considers_possible("alice", "q", "w1") is True


def test_everyone_knows_and_common_knowledge():
    validator = ModalTruthValidator()

    # Muddy Children / Coordinated Attack style frame
    # w1: p is True
    # w2: p is True
    # w3: p is False
    validator.add_world(KripkeWorld("w1", {"p": True}))
    validator.add_world(KripkeWorld("w2", {"p": True}))
    validator.add_world(KripkeWorld("w3", {"p": False}))

    # Alice only accesses w1 and w2
    validator.add_accessibility("alice", "w1", "w2", enforce_s5=True)
    # Bob accesses w2 and w3
    validator.add_accessibility("bob", "w2", "w3", enforce_s5=True)

    # In w1, Alice knows p
    assert validator.agent_knows("alice", "p", "w1") is True

    # Bob in w1 only accesses w1 (default reflexivity)
    assert validator.agent_knows("bob", "p", "w1") is True

    # Everyone in group {alice, bob} knows p in w1
    assert validator.everyone_knows(["alice", "bob"], "p", "w1") is True

    # But is p Common Knowledge?
    # No, because w1 ->(alice) w2 ->(bob) w3 where p is False!
    assert validator.common_knowledge(["alice", "bob"], "p", "w1") is False


def test_s5_axioms_audit():
    validator = ModalTruthValidator()
    validator.add_world(KripkeWorld("w1", {"phi": True}))
    validator.add_world(KripkeWorld("w2", {"phi": True}))

    validator.add_accessibility("agent-1", "w1", "w2", enforce_s5=True)

    audit = validator.verify_s5_axioms("agent-1", "phi", "w1")
    assert audit["axiom_t"] is True
    assert audit["axiom_4"] is True
    assert audit["axiom_5"] is True
    assert audit["s5_consistent"] is True
