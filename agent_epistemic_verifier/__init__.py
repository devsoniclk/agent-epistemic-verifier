"""
agent-epistemic-verifier: Autonomous Epistemic Truth-Maintenance, AGM Belief Revision & Hallucination Containment Engine for AI Swarms.
"""

from __future__ import annotations

__version__ = "0.1.0"
__author__ = "Lakshitha Dananjaya"

from agent_epistemic_verifier.belief_revision import BeliefRevisionEngine
from agent_epistemic_verifier.circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerTrippedError,
)
from agent_epistemic_verifier.engine import EpistemicVerifierEngine
from agent_epistemic_verifier.epistemic_graph import (
    EpistemicCycleError,
    EpistemicGraph,
    MissingPremiseError,
)
from agent_epistemic_verifier.hallucination_firewall import HallucinationFirewall
from agent_epistemic_verifier.ledger import CryptographicLedger
from agent_epistemic_verifier.modal_validator import ModalTruthValidator
from agent_epistemic_verifier.symbolic_ast import SymbolicASTEvaluator, UnsafeExpressionError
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
    ModalOperator,
    Proposition,
    RevisionOperation,
    RevisionResult,
    TaintLevel,
    ToolCall,
    ToolResult,
    VerificationProof,
    ViolationType,
)

__all__ = [
    "__version__",
    "EpistemicVerifierEngine",
    "EpistemicGraph",
    "BeliefRevisionEngine",
    "ModalTruthValidator",
    "HallucinationFirewall",
    "SymbolicASTEvaluator",
    "TaintTracker",
    "CircuitBreaker",
    "CryptographicLedger",
    "EpistemicCycleError",
    "MissingPremiseError",
    "CircuitBreakerTrippedError",
    "UnsafeExpressionError",
    "Proposition",
    "EvidenceNode",
    "EvidenceType",
    "EpistemicStatus",
    "RevisionOperation",
    "RevisionResult",
    "KripkeWorld",
    "KripkeFrame",
    "ModalOperator",
    "HallucinationAlert",
    "ToolCall",
    "ToolResult",
    "InvariantRule",
    "CanaryToken",
    "VerificationProof",
    "ActionVerdict",
    "ViolationType",
    "TaintLevel",
    "CircuitBreakerState",
]
