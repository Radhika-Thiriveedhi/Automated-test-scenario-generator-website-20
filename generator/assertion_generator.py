"""Static AST outcome inference, Pytest assertion synthesis, and assertion quality scoring."""

from __future__ import annotations

import ast
import operator
from typing import Any


_SAFE_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_SAFE_CMPOPS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.In: lambda a, b: a in b,
    ast.NotIn: lambda a, b: a not in b,
    ast.Is: lambda a, b: a is b,
    ast.IsNot: lambda a, b: a is not b,
}

_SAFE_BUILTINS = {
    "round": round,
    "len": len,
    "abs": abs,
    "min": min,
    "max": max,
    "int": int,
    "float": float,
    "str": str,
    "bool": bool,
}


class _StaticEvalUnknown(Exception):
    """Raised when static AST evaluation hits non-trivial control flow or external state."""


class _StaticReturnSignal(Exception):
    def __init__(self, value: Any) -> None:
        self.value = value


class _StaticRaiseSignal(Exception):
    def __init__(self, exc_name: str, detail: str = "") -> None:
        self.exc_name = exc_name
        self.detail = detail


def _eval_expr(node: ast.AST, env: dict[str, Any], self_attrs: dict[str, Any], depth: int = 0) -> Any:
    if depth > 25:
        raise _StaticEvalUnknown()
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in env:
            return env[node.id]
        raise _StaticEvalUnknown()
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "self":
        if node.attr in self_attrs:
            return self_attrs[node.attr]
        raise _StaticEvalUnknown()
    if isinstance(node, ast.List):
        return [_eval_expr(e, env, self_attrs, depth + 1) for e in node.elts]
    if isinstance(node, ast.Tuple):
        return tuple(_eval_expr(e, env, self_attrs, depth + 1) for e in node.elts)
    if isinstance(node, ast.Dict):
        return {
            _eval_expr(k, env, self_attrs, depth + 1): _eval_expr(v, env, self_attrs, depth + 1)
            for k, v in zip(node.keys, node.values)
            if k is not None
        }
    if isinstance(node, ast.UnaryOp):
        val = _eval_expr(node.operand, env, self_attrs, depth + 1)
        if isinstance(node.op, ast.USub):
            return -val
        if isinstance(node.op, ast.UAdd):
            return +val
        if isinstance(node.op, ast.Not):
            return not val
        raise _StaticEvalUnknown()
    if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_BINOPS:
        left = _eval_expr(node.left, env, self_attrs, depth + 1)
        right = _eval_expr(node.right, env, self_attrs, depth + 1)
        if isinstance(node.op, ast.Pow) and isinstance(right, (int, float)) and abs(right) > 100:
            raise _StaticEvalUnknown()
        return _SAFE_BINOPS[type(node.op)](left, right)
    if isinstance(node, ast.BoolOp):
        if isinstance(node.op, ast.And):
            result = True
            for val_node in node.values:
                result = bool(_eval_expr(val_node, env, self_attrs, depth + 1))
                if not result:
                    return False
            return True
        if isinstance(node.op, ast.Or):
            for val_node in node.values:
                if _eval_expr(val_node, env, self_attrs, depth + 1):
                    return True
            return False
    if isinstance(node, ast.Compare):
        left = _eval_expr(node.left, env, self_attrs, depth + 1)
        for op, comp in zip(node.ops, node.comparators):
            right = _eval_expr(comp, env, self_attrs, depth + 1)
            fn = _SAFE_CMPOPS.get(type(op))
            if fn is None or not fn(left, right):
                return False
            left = right
        return True
    if isinstance(node, ast.IfExp):
        cond = _eval_expr(node.test, env, self_attrs, depth + 1)
        branch = node.body if cond else node.orelse
        return _eval_expr(branch, env, self_attrs, depth + 1)
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Name) and node.func.id in _SAFE_BUILTINS and not node.keywords:
            args = [_eval_expr(a, env, self_attrs, depth + 1) for a in node.args]
            return _SAFE_BUILTINS[node.func.id](*args)
        if isinstance(node.func, ast.Attribute):
            target = _eval_expr(node.func.value, env, self_attrs, depth + 1)
            attr = node.func.attr
            if isinstance(target, str) and attr in ("strip", "lower", "upper"):
                return getattr(target, attr)()
            if isinstance(target, str) and attr == "partition" and len(node.args) == 1:
                sep = _eval_expr(node.args[0], env, self_attrs, depth + 1)
                return target.partition(sep)
    raise _StaticEvalUnknown()


def _exec_stmts(
    stmts: list[ast.stmt], env: dict[str, Any], self_attrs: dict[str, Any], steps: list[int]
) -> None:
    for stmt in stmts:
        steps[0] += 1
        if steps[0] > 60:
            raise _StaticEvalUnknown()
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str):
            continue
        if isinstance(stmt, ast.If):
            cond = _eval_expr(stmt.test, env, self_attrs)
            if cond:
                _exec_stmts(stmt.body, env, self_attrs, steps)
            elif stmt.orelse:
                _exec_stmts(stmt.orelse, env, self_attrs, steps)
        elif isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            tgt = stmt.targets[0]
            val = _eval_expr(stmt.value, env, self_attrs)
            if isinstance(tgt, ast.Name):
                env[tgt.id] = val
            elif isinstance(tgt, ast.Tuple):
                if isinstance(val, (tuple, list)) and len(tgt.elts) == len(val):
                    for elt, item in zip(tgt.elts, val):
                        if isinstance(elt, ast.Name):
                            env[elt.id] = item
                else:
                    raise _StaticEvalUnknown()
            elif isinstance(tgt, ast.Attribute) and isinstance(tgt.value, ast.Name) and tgt.value.id == "self":
                self_attrs[tgt.attr] = val
            else:
                raise _StaticEvalUnknown()
        elif isinstance(stmt, ast.AugAssign) and isinstance(stmt.target, ast.Name) and type(stmt.op) in _SAFE_BINOPS:
            cur = env.get(stmt.target.id)
            if cur is None:
                raise _StaticEvalUnknown()
            env[stmt.target.id] = _SAFE_BINOPS[type(stmt.op)](cur, _eval_expr(stmt.value, env, self_attrs))
        elif isinstance(stmt, ast.Return):
            val = _eval_expr(stmt.value, env, self_attrs) if stmt.value is not None else None
            raise _StaticReturnSignal(val)
        elif isinstance(stmt, ast.Raise):
            exc_name = "Exception"
            detail = ""
            if isinstance(stmt.exc, ast.Call) and isinstance(stmt.exc.func, ast.Name):
                exc_name = stmt.exc.func.id
                if stmt.exc.args and isinstance(stmt.exc.args[0], ast.Constant):
                    detail = str(stmt.exc.args[0].value)
            elif isinstance(stmt.exc, ast.Name):
                exc_name = stmt.exc.id
            raise _StaticRaiseSignal(exc_name, detail)
        else:
            raise _StaticEvalUnknown()


def evaluate_static_outcome(
    func_record: dict[str, Any],
    input_args: list[Any],
    input_kwargs: dict[str, Any],
    self_defaults: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Statically interpret pure AST statements on candidate literals without executing target code."""
    func_node = func_record.get("ast_node")
    if func_node is None:
        return {"resolved": False, "kind": "unknown", "value": None, "exception": "", "note": ""}

    env: dict[str, Any] = {}
    callable_params = [p for p in func_record.get("parameters", []) if p.get("kind") not in ("self", "cls")]

    for idx, param in enumerate(callable_params):
        pname = param["name"].lstrip("*")
        if idx < len(input_args):
            env[pname] = input_args[idx]
        elif pname in input_kwargs:
            env[pname] = input_kwargs[pname]
        elif param.get("has_default"):
            try:
                env[pname] = ast.literal_eval(param["default_value"])
            except Exception:
                pass

    self_attrs = dict(self_defaults or {"precision": 2, "stock": 20, "credits": 12, "unit_price": 50.0})

    try:
        _exec_stmts(func_node.body, env, self_attrs, [0])
        return {"resolved": True, "kind": "return", "value": None, "exception": "", "note": ""}
    except _StaticReturnSignal as ret:
        return {"resolved": True, "kind": "return", "value": ret.value, "exception": "", "note": ""}
    except _StaticRaiseSignal as exc:
        return {
            "resolved": True,
            "kind": "raise",
            "value": None,
            "exception": exc.exc_name,
            "note": exc.detail,
        }
    except (ZeroDivisionError, TypeError, ValueError, IndexError, KeyError) as runtime_exc:
        exc_name = type(runtime_exc).__name__
        return {
            "resolved": True,
            "kind": "raise",
            "value": None,
            "exception": exc_name,
            "note": f"Static AST evaluation detected {exc_name}: {runtime_exc}",
        }
    except _StaticEvalUnknown:
        return {"resolved": False, "kind": "unknown", "value": None, "exception": "", "note": ""}


def generate_assertion(
    call_expr: str,
    expected_value: Any = None,
    expected_exception: str = "",
    has_exact_value: bool = False,
    inferred_return_type: str = "Any",
) -> str:
    """Build a clean, idiomatic Pytest assertion statement."""
    if expected_exception:
        return f"with pytest.raises({expected_exception}):\n        {call_expr}"
    if has_exact_value:
        return f"assert {call_expr} == {repr(expected_value)}"
    if inferred_return_type in ("int", "float", "str", "bool", "list", "dict"):
        return f"result = {call_expr}\n    assert isinstance(result, {inferred_return_type})"
    return f"result = {call_expr}\n    assert result is not None"


def score_assertion_quality(
    assertion_code: str,
    expected_value: str = "",
    expected_exception: str = "",
    category: str = "positive",
) -> int:
    """Score assertion strength (0-100) for the Test Quality Analyzer."""
    code = (assertion_code or "").strip()
    if not code:
        return 20
    if "pytest.raises(" in code and expected_exception:
        return 95
    if "==" in code or "approx(" in code:
        return 96 if expected_value != "" else 85
    if "isinstance(" in code:
        return 68
    if "is not None" in code:
        return 45 if category != "edge" else 55
    return 72
