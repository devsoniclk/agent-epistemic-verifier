"""
Types, enums, and data models for agent-epistemic-verifier.
Formal Epistemic Truth-Maintenance, AGM Belief Revision, Modal Logic & Runtime Invariant Enforcement.
"""

from __future__ import annotations

import enum
import hashlib
import json
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple


class TaintLevel(enum.IntEnum):
    """Information-flow taint levels ordered by risk severity."""
    CLEAN = 0
    SENSITIVE = 1
    UNTRUSTED = 2
    MALICIOUS = 3

    @property
    def label(self) -> str:
        return self.name

    def join(self, other: TaintLevel) -> TaintLevel:
        """Lattice upper bound (join operator)."""
        return max(self, other)


class CircuitBreakerState(str, enum.Enum):
    """Deterministic circuit breaker operational states."""
    ARMED = "ARMED"
    VERIFIED = "VERIFIED"
    TRIPPED = "TRIPPED"
    QUARANTINED = "QUARANTINED"
    REVERTED = "REVERTED"


class ActionVerdict(str, enum.Enum):
    """Verdict rendered by the epistemic verifier for a tool call or claim."""
    ALLOW = "ALLOW"
    BLOCK = "BLOCK"
    QUARANTINE = "QUARANTINE"
    AUDIT_ONLY = "AUDIT_ONLY"


class ViolationType(str, enum.Enum):
    """Categorization of formal invariant or safety breaches."""
    SCHEMA_VIOLATION = "SCHEMA_VIOLATION"
    UNAUTHORIZED_TOOL = "UNAUTHORIZED_TOOL"
    AST_INVARIANT_BREACH = "AST_INVARIANT_BREACH"
    TAINT_SINK_LEAK = "TAINT_SINK_LEAK"
    CANARY_EXFILTRATION = "CANARY_EXFILTRATION"
    SECRET_EXFILTRATION = "SECRET_EXFILTRATION"
    POSTCONDITION_FAILED = "POSTCONDITION_FAILED"
    CIRCUIT_TRIPPED = "CIRCUIT_TRIPPED"
    CONTRADICTION_DETECTED = "CONTRADICTION_DETECTED"
    INVALIDATED_PREMISE = "INVALIDATED_PREMISE"
    MODAL_KNOWLEDGE_BREACH = "MODAL_KNOWLEDGE_BREACH"
    HALLUCINATION_PROPAGATION = "HALLUCINATION_PROPAGATION"


class EpistemicStatus(str, enum.Enum):
    """Epistemic acceptance status of propositions within the belief network."""
    UNKNOWN = "UNKNOWN"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    CONTRADICTORY = "CONTRADICTORY"
    QUARANTINED = "QUARANTINED"


class EvidenceType(str, enum.Enum):
    """Origin taxonomy of epistemic evidence."""
    AXIOM = "AXIOM"
    OBSERVATION = "OBSERVATION"
    TOOL_OUTPUT = "TOOL_OUTPUT"
    DEDUCTION = "DEDUCTION"
    AGENT_REPORT = "AGENT_REPORT"
    CONSENSUS = "CONSENSUS"


class RevisionOperation(str, enum.Enum):
    """AGM belief revision operators."""
    EXPANSION = "EXPANSION"      # K + phi: deductive closure with new belief
    CONTRACTION = "CONTRACTION"  # K - phi: minimal withdrawal of belief
    REVISION = "REVISION"        # K * phi: consistent incorporation via Levi identity


class ModalOperator(str, enum.Enum):
    """Modal epistemic logic operators under Kripke semantics."""
    KNOWS = "KNOWS"                      # Box_i: Agent i knows phi in all accessible worlds
    POSSIBLE = "POSSIBLE"                # Diamond_i: Agent i considers phi possible
    COMMON_KNOWLEDGE = "COMMON_KNOWLEDGE"# C_G: Common knowledge among group G


@dataclass
class EvidenceNode:
    """Attestation or grounding source backing a proposition."""
    evidence_id: str
    source: str
    evidence_type: EvidenceType
    payload: Any
    confidence: float = 1.0
    timestamp: float = field(default_factory=time.time)
    signature: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        res["evidence_type"] = self.evidence_type.value
        return res


@dataclass
class Proposition:
    """Formal atomic or compound claim registered in the EpistemicGraph."""
    prop_id: str
    statement: str
    confidence: float = 1.0  # 0.0 to 1.0
    premise_ids: List[str] = field(default_factory=list)
    evidence_ids: List[str] = field(default_factory=list)
    negation_id: Optional[str] = None
    entrenchment: float = 0.5  # AGM epistemic entrenchment [0.0, 1.0]
    status: EpistemicStatus = EpistemicStatus.ACCEPTED
    author_agent: Optional[str] = None
    created_at: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        res["status"] = self.status.value
        return res


@dataclass
class RevisionResult:
    """Outcome of an AGM belief revision or contraction cycle."""
    operation: RevisionOperation
    target_prop_id: str
    retracted_prop_ids: List[str] = field(default_factory=list)
    added_prop_ids: List[str] = field(default_factory=list)
    inconsistent_premise_ids: List[str] = field(default_factory=list)
    agm_compliant: bool = True
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        res["operation"] = self.operation.value
        return res


@dataclass
class KripkeWorld:
    """Possible epistemic world under Kripke semantics."""
    world_id: str
    valuation: Dict[str, bool] = field(default_factory=dict)  # prop_id -> True/False
    description: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class KripkeFrame:
    """S5 multi-agent epistemic frame (W, R_1, ..., R_n)."""
    worlds: Dict[str, KripkeWorld] = field(default_factory=dict)
    # relations[agent_id][source_world] = set(accessible_worlds)
    relations: Dict[str, Dict[str, Set[str]]] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "worlds": {wid: w.to_dict() for wid, w in self.worlds.items()},
            "relations": {
                aid: {wid: list(acc) for wid, acc in m.items()}
                for aid, m in self.relations.items()
            },
        }


@dataclass
class HallucinationAlert:
    """Security alert raised when an agent generates ungrounded or contradictory claims."""
    alert_id: str
    agent_id: str
    proposition_id: str
    conflicting_prop_id: Optional[str] = None
    reason: str = ""
    severity: str = "HIGH"
    quarantined: bool = True
    timestamp: float = field(default_factory=time.time)
    trace_context: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ToolCall:
    """Represents an intercepted tool invocation before execution."""
    tool_name: str
    arguments: Dict[str, Any]
    call_id: str
    timestamp: float = field(default_factory=time.time)
    context_metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ToolResult:
    """Represents the output returned by a tool after execution."""
    call_id: str
    tool_name: str
    output: Any
    status: str = "success"
    taint: TaintLevel = TaintLevel.CLEAN
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        res["taint"] = self.taint.name
        return res


@dataclass
class InvariantRule:
    """Formal precondition or postcondition contract."""
    rule_id: str
    name: str
    description: str
    condition_expr: str
    severity: str = "ERROR"
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CanaryToken:
    """Synthetic honeypot token injected into agent environment."""
    token_id: str
    token_value: str
    associated_resource: str
    created_at: float = field(default_factory=time.time)
    status: str = "ACTIVE"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class VerificationProof:
    """Cryptographically bound receipt of an epistemic verification cycle."""
    proof_id: str
    call_id: str
    tool_name: str
    verdict: ActionVerdict
    violations: List[Dict[str, Any]]
    taint_level: TaintLevel
    circuit_state: CircuitBreakerState
    state_hash: str
    parent_hash: str
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        res = asdict(self)
        res["verdict"] = self.verdict.value
        res["taint_level"] = self.taint_level.name
        res["circuit_state"] = self.circuit_state.value
        return res

    def compute_hash(self) -> str:
        """Compute SHA-256 state seal incorporating parent hash."""
        payload = {
            "proof_id": self.proof_id,
            "call_id": self.call_id,
            "tool_name": self.tool_name,
            "verdict": self.verdict.value,
            "violations": self.violations,
            "taint_level": self.taint_level.name,
            "circuit_state": self.circuit_state.value,
            "parent_hash": self.parent_hash,
            "timestamp": self.timestamp,
        }
        encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()
