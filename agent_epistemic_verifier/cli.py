"""
Command-Line Interface for agent-epistemic-verifier.
Provides command-line diagnostics, AGM belief revision, modal audits, and latency benchmarking.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from typing import Any, Dict, List, Optional

from agent_epistemic_verifier import __version__
from agent_epistemic_verifier.engine import EpistemicVerifierEngine
from agent_epistemic_verifier.types import ActionVerdict, EvidenceType


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-epistemic-verifier",
        description="Autonomous Epistemic Truth-Maintenance, Formal AGM Belief Revision & Hallucination Containment Engine",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    # info
    subparsers.add_parser("info", help="Display engine status, active beliefs, and Merkle root")

    # assert-claim
    claim_parser = subparsers.add_parser("claim", help="Assert a proposition through the hallucination firewall")
    claim_parser.add_argument("statement", type=str, help="Proposition text statement")
    claim_parser.add_argument("--agent", type=str, default="agent-cli", help="Agent identifier")
    claim_parser.add_argument("--confidence", type=float, default=1.0, help="Confidence value (0.0 to 1.0)")
    claim_parser.add_argument("--entrenchment", type=float, default=0.5, help="AGM epistemic entrenchment (0.0 to 1.0)")

    # revise
    revise_parser = subparsers.add_parser("revise", help="Perform formal AGM belief revision via Levi identity")
    revise_parser.add_argument("statement", type=str, help="Candidate proposition statement")
    revise_parser.add_argument("--entrenchment", type=float, default=0.7, help="Epistemic entrenchment")

    # modal
    modal_parser = subparsers.add_parser("modal", help="Evaluate modal knowledge Box_i phi in a possible world")
    modal_parser.add_argument("prop_id", type=str, help="Proposition ID")
    modal_parser.add_argument("--agent", type=str, default="agent-1", help="Agent identifier")
    modal_parser.add_argument("--world", type=str, default="w1", help="Target possible world ID")

    # benchmark
    bench_parser = subparsers.add_parser("benchmark", help="Run high-throughput epistemic verification benchmarks")
    bench_parser.add_argument("--cycles", type=int, default=1000, help="Number of verification cycles")

    return parser


def cmd_info(engine: EpistemicVerifierEngine) -> int:
    summary = engine.export_summary()
    print("=== Epistemic Verifier Engine ===")
    print(f"Version:            {__version__}")
    print(f"Circuit Breaker:    {summary['circuit_breaker']}")
    print(f"Active Beliefs:     {summary['active_beliefs_count']}")
    print(f"Total Propositions: {summary['total_propositions']}")
    print(f"Hallucination Alerts: {summary['hallucination_alerts_count']}")
    print(f"Merkle State Root:  {summary['merkle_root']}")
    return 0


def cmd_claim(engine: EpistemicVerifierEngine, args: argparse.Namespace) -> int:
    verdict, prop, alert = engine.assert_claim(
        statement=args.statement,
        agent_id=args.agent,
        confidence=args.confidence,
        entrenchment=args.entrenchment,
    )
    print(f"Verdict:        {verdict.value}")
    print(f"Proposition ID: {prop.prop_id}")
    print(f"Confidence:     {prop.confidence:.2f}")
    if alert:
        print(f"Alert:          {alert.reason} (Severity: {alert.severity})")
    print(f"Merkle Root:    {engine.get_merkle_root()[:16]}...")
    return 0 if verdict == ActionVerdict.ALLOW else 1


def cmd_revise(engine: EpistemicVerifierEngine, args: argparse.Namespace) -> int:
    res = engine.revise_belief(
        statement=args.statement,
        entrenchment=args.entrenchment,
    )
    print(f"Revision Status: {'SUCCESS' if res.agm_compliant else 'REJECTED'}")
    print(f"Target Prop ID:  {res.target_prop_id}")
    print(f"Retracted Props: {res.retracted_prop_ids}")
    print(f"Added Props:     {res.added_prop_ids}")
    return 0 if res.agm_compliant else 1


def cmd_modal(engine: EpistemicVerifierEngine, args: argparse.Namespace) -> int:
    # Setup standard 2-world frame
    engine.setup_epistemic_world("w1", {args.prop_id: True}, "Actual world")
    engine.setup_epistemic_world("w2", {args.prop_id: False}, "Alternative world")
    engine.add_agent_accessibility(args.agent, "w1", "w1")

    knows = engine.query_knowledge(args.agent, args.prop_id, args.world)
    possible = engine.query_possibility(args.agent, args.prop_id, args.world)
    print(f"Agent '{args.agent}' Knowledge in '{args.world}':")
    print(f"  Box_{args.agent} (Knows):       {knows}")
    print(f"  Diamond_{args.agent} (Possible): {possible}")
    return 0


def cmd_benchmark(engine: EpistemicVerifierEngine, args: argparse.Namespace) -> int:
    cycles = args.cycles
    print(f"Executing {cycles} formal epistemic assertion cycles...")
    start_t = time.perf_counter()

    for i in range(cycles):
        engine.assert_claim(
            statement=f"Sensor observation parameter reading cycle {i}",
            agent_id=f"agent-{i % 5}",
            confidence=0.95,
            entrenchment=0.5,
        )

    duration = time.perf_counter() - start_t
    ops_sec = cycles / duration
    latency_us = (duration / cycles) * 1_000_000

    print("=== Benchmark Results ===")
    print(f"Total Cycles:     {cycles}")
    print(f"Duration:         {duration:.4f} s")
    print(f"Throughput:       {ops_sec:,.0f} ops/sec")
    print(f"Avg Latency:      {latency_us:.2f} µs/op")
    print(f"Chain Integrity:  {engine.audit_ledger()[0]}")
    print(f"Merkle Root:      {engine.get_merkle_root()[:16]}...")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 0

    if not args.command:
        parser.print_help()
        return 0

    engine = EpistemicVerifierEngine()

    if args.command == "info":
        return cmd_info(engine)
    elif args.command == "claim":
        return cmd_claim(engine, args)
    elif args.command == "revise":
        return cmd_revise(engine, args)
    elif args.command == "modal":
        return cmd_modal(engine, args)
    elif args.command == "benchmark":
        return cmd_benchmark(engine, args)

    return 0


if __name__ == "__main__":
    sys.exit(main())
