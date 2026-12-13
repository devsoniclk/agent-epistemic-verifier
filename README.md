# agent-epistemic-verifier

[![CI](https://github.com/devsoniclk/agent-epistemic-verifier/actions/workflows/ci.yml/badge.svg)](https://github.com/devsoniclk/agent-epistemic-verifier/actions)
[![PyPI version](https://img.shields.io/badge/pypi-v0.1.0-blue.svg)](https://pypi.org/project/agent-epistemic-verifier/)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![Coverage](https://img.shields.io/badge/coverage-83%25-brightgreen.svg)]()

> **Autonomous Epistemic Truth-Maintenance, Formal AGM Belief Revision, Modal S5 Epistemic Logic & Hallucination Containment Engine for AI Agent Swarms.**

---

## Overview

Autonomous multi-agent swarms lack formal epistemic truth maintenance. When intermediate reasoning agents hallucinate, make ungrounded assumptions, or accept unverified claims, downstream reasoning trees suffer **catastrophic epistemic cascade failure**. Traditional post-hoc text evaluation metrics fail to prevent real-time poison propagation across multi-agent pipelines.

`agent-epistemic-verifier` provides a mathematical and runtime defense infrastructure for autonomous agent swarms:
- **Directed Acyclic Epistemic Graph (`EpistemicGraph`)**: Causal proposition dependencies, empirical evidence grounding, cycle detection, and automated invalidation cascades.
- **Formal AGM Belief Revision (`BeliefRevisionEngine`)**: Implementation of the Alchourrón-Gärdenfors-Makinson postulates using Epistemic Entrenchment ordering, the Levi Identity ($K * \phi = (K \div \neg \phi) + \phi$), and the Harper Identity ($K \div \phi = K \cap (K * \neg \phi)$).
- **Modal Epistemic Logic (`ModalTruthValidator`)**: Full Kripke S5 epistemic frame validation ($W, R_1, \dots, R_n$) evaluating agent knowledge ($\Box_i \phi$), epistemic possibility ($\Diamond_i \phi$), group knowledge ($E_G \phi$), and distributed common knowledge ($C_G \phi$).
- **Real-Time Hallucination Firewall (`HallucinationFirewall`)**: Intercepts reasoning traces and tool outputs, traps ungrounded premises and direct contradictions, quarantines untrusted agents, and deterministically halts execution via state-machine circuit breakers.
- **Information-Flow Taint & Honeypot Tracking (`TaintTracker`)**: Information-flow lattice tracking with synthetic canary token injection and secret exfiltration defense.
- **Cryptographic Audit Ledger (`CryptographicLedger`)**: Tamper-evident SHA-256 hash-chained verification proofs with binary Merkle state roots.
- **FastMCP Protocol Suite & CLI**: Direct integration into LLM hosts via Model Context Protocol stdio tools.

---

## System Architecture

```
                    ┌────────────────────────────────────────────────────────┐
                    │               Autonomous Agent Swarm Trace              │
                    └───────────────────────────┬────────────────────────────┘
                                                │
                                                ▼
┌──────────────────────────────────────────────────────────────────────────────────────────┐
│                             EpistemicVerifierEngine Facade                               │
│                                                                                          │
│   ┌───────────────────────────┐                     ┌────────────────────────────────┐   │
│   │   HallucinationFirewall   │ ◄── Intercepts ──── │     SymbolicASTEvaluator       │   │
│   │                           │                     │ (Sandboxed Invariant Checking) │   │
│   │ • Ungrounded premise trap │                     └────────────────────────────────┘   │
│   │ • Contradiction quarantine│                                                          │
│   │ • Overconfidence downgrade│                     ┌────────────────────────────────┐   │
│   └─────────────┬─────────────┘                     │         TaintTracker           │   │
│                 │                                   │ (Lattice Join & Canary Probes) │   │
│                 ▼                                   └────────────────────────────────┘   │
│   ┌───────────────────────────┐                                                          │
│   │      EpistemicGraph       │ ◄────────────────────────────────────────────────────┐   │
│   │  (Propositions & Evidence)│                                                      │   │
│   │                           │                                                      │   │
│   │ • Causal dependency DAG   │                                                      │   │
│   │ • Cycle detection         │                                                      │   │
│   │ • Invalidation cascades   │                                                      │   │
│   └─────────────┬─────────────┘                                                      │   │
│                 │                                                                    │   │
│                 ▼                                                                    │   │
│   ┌───────────────────────────┐                     ┌────────────────────────────────┤   │
│   │   BeliefRevisionEngine    │                     │      ModalTruthValidator       │   │
│   │   (Formal AGM Postulates) │                     │     (Kripke S5 Semantics)      │   │
│   │                           │                     │                                │   │
│   │ • K + phi (Expansion)     │                     │ • Box_i phi (Knowledge)        │   │
│   │ • K - phi (Contraction)   │                     │ • Diamond_i phi (Possibility)  │   │
│   │ • K * phi (Levi Identity) │                     │ • C_G phi (Common Knowledge)   │   │
│   └─────────────┬─────────────┘                     └────────────────────────────────┘   │
│                 │                                                                        │
│                 ▼                                                                        │
│   ┌──────────────────────────────────────────────────────────────────────────────────┐   │
│   │                 CryptographicLedger (SHA-256 Hash Chain)                         │   │
│   │                State Root = MerkleRoot(Proof_0 ... Proof_N)                      │   │
│   └──────────────────────────────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Installation

```bash
pip install "git+https://github.com/devsoniclk/agent-epistemic-verifier.git"
```

Or install from source with development tools:

```bash
git clone https://github.com/devsoniclk/agent-epistemic-verifier.git
cd agent-epistemic-verifier
pip install -e ".[dev]"
```

---

## Quickstart

### 1. Grounding Claims & Intercepting Hallucinations

```python
from agent_epistemic_verifier.engine import EpistemicVerifierEngine
from agent_epistemic_verifier.types import ActionVerdict, EvidenceType

engine = EpistemicVerifierEngine()

# 1. Register verified empirical grounding
ev = engine.register_evidence(
    source="telemetry_agent",
    evidence_type=EvidenceType.OBSERVATION,
    payload={"cluster_status": "HEALTHY", "active_nodes": 64},
    confidence=0.99,
)

# 2. Assert grounded proposition
verdict, prop, alert = engine.assert_claim(
    statement="Cluster has 64 active healthy nodes",
    agent_id="agent-sre",
    evidence_ids=[ev.evidence_id],
    entrenchment=0.8,
)
assert verdict == ActionVerdict.ALLOW

# 3. Intercept fabricated / ungrounded claim from untrusted agent
verdict, rogue_prop, alert = engine.assert_claim(
    statement="All customer databases wiped",
    agent_id="agent-untrusted",
    premise_ids=["fabricated_premise_id"],
)
# Firewall catches missing premise and quarantines claim
assert verdict == ActionVerdict.QUARANTINE
print(f"Quarantined: {alert.reason}")
```

### 2. Formal AGM Belief Revision (Levi Identity)

```python
# Initial belief with entrenchment 0.5
engine.assert_claim("Database connection pool is reachable", entrenchment=0.5)

# New conflicting observation with higher entrenchment (0.9 > 0.5)
# Engine automatically applies Levi identity: K * phi = (K - ¬phi) + phi
rev_result = engine.revise_belief("Database connection pool is not reachable", entrenchment=0.9)

assert rev_result.agm_compliant is True
print(f"Retracted contradictory beliefs: {rev_result.retracted_prop_ids}")
print(f"Added verified belief: {rev_result.added_prop_ids}")
```

### 3. Modal Epistemic Logic (Kripke S5 Semantics)

```python
# Setup possible epistemic worlds
engine.setup_epistemic_world("w_live", {"oracle_synced": True})
engine.setup_epistemic_world("w_partition", {"oracle_synced": False})

# Agent Alice only accesses w_live
engine.add_agent_accessibility("alice", "w_live", "w_live")
# Agent Bob accesses both w_live and w_partition (epistemic uncertainty)
engine.add_agent_accessibility("bob", "w_live", "w_partition")

# Alice knows the oracle is synced (Box_alice holds)
assert engine.query_knowledge("alice", "oracle_synced", "w_live") is True

# Bob does not know (fails in w_partition), but considers it possible (Diamond_bob holds)
assert engine.query_knowledge("bob", "oracle_synced", "w_live") is False
assert engine.query_possibility("bob", "oracle_synced", "w_live") is True
```

---

## Performance & Benchmarks

Benchmarked on Apple M-Series hardware (Python 3.9):

| Operation | Throughput | Latency (Avg) | Latency (p99) |
| :--- | :---: | :---: | :---: |
| **Epistemic Assertion + Proof Sealing** | **40,939 ops/sec** | **24.43 µs** | **62.75 µs** |
| **Modal Epistemic Query ($\Box_i \phi$)** | **848,127 ops/sec** | **1.18 µs** | **1.33 µs** |
| **AGM Belief Revision (Levi Identity)** | **31,450 ops/sec** | **31.79 µs** | **78.20 µs** |
| **Symbolic AST Precondition Invariant** | **124,000 ops/sec** | **8.06 µs** | **19.50 µs** |

Run benchmarks locally:
```bash
python benchmarks/run_benchmarks.py
```

---

## Model Context Protocol (FastMCP)

Run as an MCP server for Claude Desktop, Cursor, or OpenBot:

```bash
python -m agent_epistemic_verifier.mcp_server
```

### Supported MCP Tools:
- `epistemic_assert_claim`: Assert claims through the Hallucination Firewall.
- `epistemic_revise_belief`: Apply formal AGM belief evolution.
- `epistemic_modal_query`: Query agent knowledge ($\Box_i$) and epistemic possibility ($\Diamond_i$).
- `epistemic_audit_ledger`: Cryptographically verify proof chain integrity and compute Merkle roots.

---

## Command-Line Interface (CLI)

```bash
# Inspect engine state & Merkle root
agent-epistemic-verifier info

# Assert a proposition through the firewall
agent-epistemic-verifier claim "System is healthy" --confidence 0.99

# Perform an AGM belief revision
agent-epistemic-verifier revise "System is under maintenance" --entrenchment 0.8

# Run latency benchmark
agent-epistemic-verifier benchmark --cycles 1000
```

---

## Testing

Run the full automated test suite (61 tests):

```bash
pytest tests -v --cov=agent_epistemic_verifier
```

---

## License

Apache License 2.0. See [LICENSE](LICENSE) for details.

Copyright (c) 2026 Lakshitha Dananjaya (devsoniclk).
