"""Unit tests for agent_epistemic_verifier.cli."""

import pytest
from agent_epistemic_verifier.cli import main


def test_cli_help(capsys):
    ret = main(["--help"])
    assert ret == 0
    captured = capsys.readouterr()
    assert "agent-epistemic-verifier" in captured.out


def test_cli_info(capsys):
    ret = main(["info"])
    assert ret == 0
    captured = capsys.readouterr()
    assert "Epistemic Verifier Engine" in captured.out
    assert "Circuit Breaker" in captured.out


def test_cli_claim(capsys):
    ret = main(["claim", "Telemetry heartbeat active", "--confidence", "0.95"])
    assert ret == 0
    captured = capsys.readouterr()
    assert "Verdict:        ALLOW" in captured.out


def test_cli_revise(capsys):
    ret = main(["revise", "Consensus round complete", "--entrenchment", "0.8"])
    assert ret == 0
    captured = capsys.readouterr()
    assert "Revision Status: SUCCESS" in captured.out


def test_cli_modal(capsys):
    ret = main(["modal", "prop_123", "--agent", "test-agent", "--world", "w1"])
    assert ret == 0
    captured = capsys.readouterr()
    assert "Box_test-agent" in captured.out


def test_cli_benchmark(capsys):
    ret = main(["benchmark", "--cycles", "50"])
    assert ret == 0
    captured = capsys.readouterr()
    assert "=== Benchmark Results ===" in captured.out
    assert "Throughput:" in captured.out
