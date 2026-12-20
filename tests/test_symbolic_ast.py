"""Unit tests for agent_epistemic_verifier.symbolic_ast."""

import pytest
from agent_epistemic_verifier.symbolic_ast import (
    SymbolicASTChecker,
    SymbolicASTEvaluator,
    SymbolicEvaluationError,
    UnsafeExpressionError,
)
from agent_epistemic_verifier.types import InvariantRule


def test_basic_arithmetic_and_comparison():
    evaluator = SymbolicASTEvaluator()
    context = {"args": {"amount": 50, "max_limit": 100}}

    assert evaluator.evaluate("args['amount'] < args['max_limit']", context) is True
    assert evaluator.evaluate("args['amount'] == 50", context) is True
    assert evaluator.evaluate("args['amount'] + 10 == 60", context) is True
    assert evaluator.evaluate("args['amount'] > 100", context) is False


def test_boolean_logic():
    evaluator = SymbolicASTEvaluator()
    context = {"is_admin": True, "auth_level": 3}

    assert evaluator.evaluate("is_admin and auth_level >= 3", context) is True
    assert evaluator.evaluate("not is_admin or auth_level < 2", context) is False


def test_regex_matching_function():
    evaluator = SymbolicASTEvaluator()
    context = {"email": "security@corp.io", "url": "https://api.gateway.internal/v1"}

    assert evaluator.evaluate("matches('^https://', url)", context) is True
    assert evaluator.evaluate(r"matches(r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$', email)", context) is True


def test_unsafe_expression_blocked():
    evaluator = SymbolicASTEvaluator()
    context = {}

    with pytest.raises(UnsafeExpressionError):
        evaluator.evaluate("__import__('os').system('ls')", context)

    with pytest.raises(UnsafeExpressionError):
        evaluator.evaluate("open('/etc/passwd').read()", context)

    with pytest.raises(UnsafeExpressionError):
        evaluator.evaluate("eval('1 + 1')", context)


def test_shell_injection_detection():
    evaluator = SymbolicASTEvaluator()

    valid_cmd = "git status --short"
    passed, err = evaluator.check_shell_injection(valid_cmd)
    assert passed is True
    assert err is None

    bad_cmd = "cat file.txt | bash"
    passed, err = evaluator.check_shell_injection(bad_cmd)
    assert passed is False
    assert "Dangerous shell operator" in err


def test_path_traversal_detection():
    evaluator = SymbolicASTEvaluator()

    valid_path = "/Users/app/data/file.json"
    passed, err = evaluator.check_path_traversal(valid_path)
    assert passed is True

    traversal_path = "/Users/app/../../etc/shadow"
    passed, err = evaluator.check_path_traversal(traversal_path)
    assert passed is False
    assert "Path traversal" in err

    root_path = "/etc/passwd"
    passed, err = evaluator.check_path_traversal(root_path)
    assert passed is False
    assert "system-critical root" in err


def test_evaluate_precondition_and_postcondition():
    evaluator = SymbolicASTEvaluator()

    rule_pre = InvariantRule(
        rule_id="r1",
        name="positive_balance",
        description="Balance must be positive",
        condition_expr="balance > 0",
    )
    passed, err = evaluator.evaluate_precondition(rule_pre, {"balance": 100})
    assert passed is True
    assert err is None

    failed_pre, err = evaluator.evaluate_precondition(rule_pre, {"balance": -5})
    assert failed_pre is False
    assert "Precondition breached" in err

    rule_post = InvariantRule(
        rule_id="r2",
        name="status_ok",
        description="Result status must be 200",
        condition_expr="result['code'] == 200",
    )
    passed_post, err = evaluator.evaluate_postcondition(rule_post, {}, {"code": 200})
    assert passed_post is True

    failed_post, err = evaluator.evaluate_postcondition(rule_post, {}, {"code": 500})
    assert failed_post is False
    assert "Postcondition breached" in err
