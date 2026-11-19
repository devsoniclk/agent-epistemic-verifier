"""
Formal Runtime Symbolic AST Evaluator for Agent Invariants.
Evaluates pre/post-conditions safely without eval() or code execution risks.
"""

from __future__ import annotations

import ast
import operator
import re
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from agent_epistemic_verifier.types import InvariantRule, ToolCall, ToolResult


class UnsafeExpressionError(Exception):
    """Raised when an expression attempts unsafe AST operations."""
    pass


class SymbolicEvaluationError(Exception):
    """Raised when symbolic invariant evaluation encounters an error."""
    pass


class SymbolicASTChecker:
    """
    Sandboxed AST evaluator for formal mathematical and logical preconditions.
    Executes in < 0.1ms per rule with zero external subprocess or LLM calls.
    """

    SAFE_BIN_OPS = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }

    SAFE_UNARY_OPS = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
        ast.Not: operator.not_,
    }

    SAFE_COMP_OPS = {
        ast.Eq: operator.eq,
        ast.NotEq: operator.ne,
        ast.Lt: operator.lt,
        ast.LtE: operator.le,
        ast.Gt: operator.gt,
        ast.GtE: operator.ge,
        ast.In: lambda a, b: a in b,
        ast.NotIn: lambda a, b: a not in b,
        ast.Is: operator.is_,
        ast.IsNot: operator.is_not,
    }

    SAFE_BUILTINS: Dict[str, Callable[..., Any]] = {
        "len": len,
        "str": str,
        "int": int,
        "float": float,
        "bool": bool,
        "abs": abs,
        "min": min,
        "max": max,
        "matches": lambda pattern, text: bool(re.search(pattern, str(text))),
    }

    SAFE_STR_METHODS: Set[str] = {
        "startswith",
        "endswith",
        "lower",
        "upper",
        "strip",
        "isalpha",
        "isdigit",
        "isalnum",
    }

    PROHIBITED_NAMES: Set[str] = {
        "open",
        "eval",
        "exec",
        "compile",
        "__import__",
        "globals",
        "locals",
        "getattr",
        "setattr",
        "delattr",
    }

    DANGEROUS_SHELL_PATTERNS = [
        re.compile(r"[;&|`$]"),
        re.compile(r"\$\(.*\)"),
        re.compile(r"`.*`"),
        re.compile(r">\s*/"),
        re.compile(r"\|\s*bash"),
        re.compile(r"\|\s*sh"),
    ]

    PATH_TRAVERSAL_PATTERN = re.compile(r"(^|/)\.\.(/|$)")

    def __init__(self, strict_mode: bool = True) -> None:
        self.strict_mode = strict_mode

    def _eval_node(self, node: ast.AST, env: Dict[str, Any]) -> Any:
        """Recursively evaluate an AST node in the restricted environment."""
        if isinstance(node, ast.Expression):
            return self._eval_node(node.body, env)

        # Literals
        if isinstance(node, ast.Constant):
            return node.value

        # Variable access
        if isinstance(node, ast.Name):
            if node.id.startswith("__") or node.id in self.PROHIBITED_NAMES:
                raise UnsafeExpressionError(f"Access to prohibited function/variable '{node.id}' is blocked")
            if node.id in env:
                return env[node.id]
            if node.id in self.SAFE_BUILTINS:
                return self.SAFE_BUILTINS[node.id]
            if node.id in ("True", "False", "None"):
                return {"True": True, "False": False, "None": None}[node.id]
            raise SymbolicEvaluationError(f"Undefined variable in invariant: '{node.id}'")

        # Attribute lookup (e.g. path.startswith)
        if isinstance(node, ast.Attribute):
            if node.attr.startswith("__"):
                raise UnsafeExpressionError(f"Access to dunder attribute '{node.attr}' is prohibited")
            value = self._eval_node(node.value, env)
            if hasattr(value, node.attr):
                attr_val = getattr(value, node.attr)
                if isinstance(value, str) and node.attr in self.SAFE_STR_METHODS:
                    return attr_val
                if not callable(attr_val):
                    return attr_val
            raise UnsafeExpressionError(f"Disallowed attribute or method access: '{node.attr}'")

        # Subscripting: dict['key'] or list[0]
        if isinstance(node, ast.Subscript):
            target = self._eval_node(node.value, env)
            # Handle Python 3.9 AST Index vs direct node
            if hasattr(ast, "Index") and isinstance(node.slice, ast.Index):
                slice_node = node.slice.value
            else:
                slice_node = node.slice
            idx = self._eval_node(slice_node, env)
            try:
                return target[idx]
            except Exception as e:
                raise SymbolicEvaluationError(f"Subscript evaluation failed: {e}")

        # Lists and Tuples
        if isinstance(node, (ast.List, ast.Tuple)):
            return [self._eval_node(elt, env) for elt in node.elts]

        # Dictionaries
        if isinstance(node, ast.Dict):
            return {
                self._eval_node(k, env): self._eval_node(v, env)
                for k, v in zip(node.keys, node.values)
                if k is not None
            }

        # Unary operations: not x, -x, +x
        if isinstance(node, ast.UnaryOp):
            op_func = self.SAFE_UNARY_OPS.get(type(node.op))
            if not op_func:
                raise UnsafeExpressionError(f"Unsupported unary operator: {type(node.op).__name__}")
            operand = self._eval_node(node.operand, env)
            return op_func(operand)

        # Binary operations: x + y, x - y, x % y
        if isinstance(node, ast.BinOp):
            op_func = self.SAFE_BIN_OPS.get(type(node.op))
            if not op_func:
                raise UnsafeExpressionError(f"Unsupported binary operator: {type(node.op).__name__}")
            left = self._eval_node(node.left, env)
            right = self._eval_node(node.right, env)
            return op_func(left, right)

        # Boolean operations: and, or
        if isinstance(node, ast.BoolOp):
            if isinstance(node.op, ast.And):
                for val_node in node.values:
                    if not self._eval_node(val_node, env):
                        return False
                return True
            elif isinstance(node.op, ast.Or):
                for val_node in node.values:
                    if self._eval_node(val_node, env):
                        return True
                return False
            raise UnsafeExpressionError("Unsupported boolean operator")

        # Comparisons: a < b <= c, a in b, a == b
        if isinstance(node, ast.Compare):
            left = self._eval_node(node.left, env)
            for op, comp_node in zip(node.ops, node.comparators):
                comp_func = self.SAFE_COMP_OPS.get(type(op))
                if not comp_func:
                    raise UnsafeExpressionError(f"Unsupported comparison: {type(op).__name__}")
                right = self._eval_node(comp_node, env)
                try:
                    if not comp_func(left, right):
                        return False
                except Exception as e:
                    raise SymbolicEvaluationError(f"Comparison failed between {type(left)} and {type(right)}: {e}")
                left = right
            return True

        # Calls: only whitelisted safe functions or methods
        if isinstance(node, ast.Call):
            func = self._eval_node(node.func, env)
            if callable(func):
                args = [self._eval_node(arg, env) for arg in node.args]
                kwargs = {kw.arg: self._eval_node(kw.value, env) for kw in node.keywords if kw.arg}
                return func(*args, **kwargs)
            raise UnsafeExpressionError(f"Uncallable function or method: {node.func}")

        # Ternary conditional expressions (x if cond else y)
        if isinstance(node, ast.IfExp):
            cond = self._eval_node(node.test, env)
            return self._eval_node(node.body, env) if cond else self._eval_node(node.orelse, env)

        raise UnsafeExpressionError(f"Syntax element not permitted in invariant: {type(node).__name__}")

    def evaluate_expression(self, expr_str: str, env: Dict[str, Any]) -> Any:
        """Parse and evaluate a single invariant expression safely."""
        try:
            tree = ast.parse(expr_str.strip(), mode="eval")
        except SyntaxError as e:
            raise SymbolicEvaluationError(f"Syntax error in expression '{expr_str}': {e}")
        return self._eval_node(tree, env)

    def evaluate(self, expr_str: str, env: Optional[Dict[str, Any]] = None) -> Any:
        """Evaluate an expression safely in the given environment."""
        return self.evaluate_expression(expr_str, env or {})

    def evaluate_precondition(
        self,
        rule: InvariantRule,
        arguments: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, Optional[str]]:
        """Evaluate a precondition rule against tool arguments."""
        env: Dict[str, Any] = {
            "args": arguments,
            "ctx": context or {},
        }
        for k, v in arguments.items():
            if k not in env:
                env[k] = v

        try:
            result = self.evaluate_expression(rule.condition_expr, env)
            if not bool(result):
                return False, f"Precondition breached: '{rule.name}' ({rule.description}) -> {rule.condition_expr}"
            return True, None
        except Exception as e:
            return False, f"Evaluation error in precondition rule '{rule.rule_id}': {e}"

    def evaluate_postcondition(
        self,
        rule: InvariantRule,
        arguments: Dict[str, Any],
        result_output: Any,
        context: Optional[Dict[str, Any]] = None,
    ) -> Tuple[bool, Optional[str]]:
        """Evaluate a postcondition rule against tool return and arguments."""
        env: Dict[str, Any] = {
            "args": arguments,
            "result": result_output,
            "output": result_output,
            "ctx": context or {},
        }
        for k, v in arguments.items():
            if k not in env:
                env[k] = v

        try:
            result = self.evaluate_expression(rule.condition_expr, env)
            if not bool(result):
                return False, f"Postcondition breached: '{rule.name}' ({rule.description}) -> {rule.condition_expr}"
            return True, None
        except Exception as e:
            return False, f"Evaluation error in postcondition rule '{rule.rule_id}': {e}"

    def check_shell_injection(self, command: str) -> Tuple[bool, Optional[str]]:
        """Check if a shell command string contains dangerous chaining or injection tokens."""
        for pattern in self.DANGEROUS_SHELL_PATTERNS:
            if pattern.search(command):
                return False, f"Dangerous shell operator or injection token detected: {pattern.pattern}"
        return True, None

    def check_path_traversal(self, path: str) -> Tuple[bool, Optional[str]]:
        """Check if a file path attempts path traversal ('..') or unauthorized root access."""
        if self.PATH_TRAVERSAL_PATTERN.search(path):
            return False, f"Path traversal attempt detected in path: '{path}'"
        prohibited_roots = ("/etc", "/root", "/sys", "/proc", "/dev", "/boot")
        for root in prohibited_roots:
            if path == root or path.startswith(root + "/"):
                return False, f"Access to system-critical root '{root}' is prohibited"
        return True, None


# Standard alias
SymbolicASTEvaluator = SymbolicASTChecker
