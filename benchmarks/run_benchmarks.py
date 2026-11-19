"""
High-Throughput Verification Benchmark Suite for agent-epistemic-verifier.
Measures latency percentiles (p50, p90, p99) and ops/second across assertion, revision, and modal checks.
"""

from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agent_epistemic_verifier.engine import EpistemicVerifierEngine


def benchmark_assertions(cycles: int = 2000) -> None:
    engine = EpistemicVerifierEngine()
    latencies = []

    for i in range(cycles):
        t0 = time.perf_counter()
        engine.assert_claim(
            statement=f"Telemetry parameter stream metric {i}",
            agent_id=f"agent-{i % 10}",
            confidence=0.98,
            entrenchment=0.5,
        )
        latencies.append((time.perf_counter() - t0) * 1_000_000)  # µs

    latencies.sort()
    p50 = latencies[int(len(latencies) * 0.50)]
    p90 = latencies[int(len(latencies) * 0.90)]
    p99 = latencies[int(len(latencies) * 0.99)]
    avg = sum(latencies) / len(latencies)
    ops = 1_000_000 / avg

    print(f"=== Epistemic Assertion Benchmark ({cycles} cycles) ===")
    print(f"  Average Latency:  {avg:.2f} µs/op")
    print(f"  p50 Latency:      {p50:.2f} µs/op")
    print(f"  p90 Latency:      {p90:.2f} µs/op")
    print(f"  p99 Latency:      {p99:.2f} µs/op")
    print(f"  Throughput:       {ops:,.0f} ops/sec")
    print(f"  Chain Valid:      {engine.audit_ledger()[0]}")
    print(f"  Merkle Root:      {engine.get_merkle_root()[:16]}...\n")


def benchmark_modal_checks(cycles: int = 5000) -> None:
    engine = EpistemicVerifierEngine()
    engine.setup_epistemic_world("w1", {"state_ok": True})
    engine.setup_epistemic_world("w2", {"state_ok": True})
    engine.add_agent_accessibility("agent-fast", "w1", "w2")

    latencies = []
    for _ in range(cycles):
        t0 = time.perf_counter()
        engine.query_knowledge("agent-fast", "state_ok", "w1")
        latencies.append((time.perf_counter() - t0) * 1_000_000)

    latencies.sort()
    avg = sum(latencies) / len(latencies)
    ops = 1_000_000 / avg
    print(f"=== Modal Epistemic Query Benchmark ({cycles} cycles) ===")
    print(f"  Average Latency:  {avg:.2f} µs/op")
    print(f"  p50 Latency:      {latencies[int(len(latencies) * 0.50)]:.2f} µs/op")
    print(f"  p99 Latency:      {latencies[int(len(latencies) * 0.99)]:.2f} µs/op")
    print(f"  Throughput:       {ops:,.0f} ops/sec\n")


if __name__ == "__main__":
    benchmark_assertions(2000)
    benchmark_modal_checks(5000)
