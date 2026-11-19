# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-11-19

### Added
- **Low-Overhead Epistemic Logic Engine**:
  - `EpistemicGraph`: Directed acyclic graph of propositions, evidence nodes, confidence intervals, and premise dependencies with cycle detection and invalidation cascades.
  - `BeliefRevisionEngine`: Full formal implementation of AGM postulates (Expansion, Contraction via Epistemic Entrenchment, and Revision via Levi & Harper identities).
  - `ModalTruthValidator`: Modal epistemic logic under Kripke S5 semantics evaluating knowledge ($K_i$), possibility ($M_i$), group knowledge ($E_G$), and common knowledge ($C_G$).
  - `HallucinationFirewall`: Real-time trace interceptor that catches ungrounded premises, direct contradictions, and isolates malfunctioning agents with deterministic circuit breaker tripping.
  - `SymbolicASTEvaluator`: Safe mathematical pre/post-condition AST evaluator with zero code-execution risk.
  - `TaintTracker`: Information-flow lattice tracking and synthetic canary honeypot exfiltration defense.
  - `CryptographicLedger`: Append-only tamper-evident verification ledger with SHA-256 hash-chaining and binary Merkle root state proofs.
- **FastMCP Server Suite & CLI**: Model Context Protocol JSON-RPC tools and CLI commands for automated auditing.
- **Automated Test Suite**: 61 automated unit and integration tests with 83% coverage.
