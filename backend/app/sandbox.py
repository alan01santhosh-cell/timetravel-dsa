"""Shared AST validation and isolated worker preamble for sandboxed Python execution."""

from __future__ import annotations

import ast

ALLOWED_MODULES: frozenset[str] = frozenset(
    {
        "math",
        "collections",
        "heapq",
        "bisect",
        "itertools",
    }
)

BLOCKED_BUILTINS: frozenset[str] = frozenset(
    {
        "open",
        "eval",
        "exec",
        "compile",
        "__import__",
        "input",
        "breakpoint",
        "globals",
        "locals",
        "vars",
        "dir",
        "getattr",
        "setattr",
        "delattr",
        "memoryview",
    }
)

BLOCKED_ATTRIBUTES: frozenset[str] = frozenset(
    {
        "format",
        "format_map",
    }
)

MINIMAL_ENV: dict[str, str] = {"PYTHONIOENCODING": "utf-8"}


class SandboxValidationError(ValueError):
    """Raised when user code violates static AST sandbox rules."""


def validate_user_code(code: str) -> None:
    """Parse user code and reject disallowed imports, builtins, and attribute escapes."""
    try:
        tree = ast.parse(code, filename="<user_code>", mode="exec")
    except SyntaxError as exc:
        raise SandboxValidationError(
            f"SyntaxError at line {exc.lineno}: {exc.msg}"
        ) from exc

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                if root_mod not in ALLOWED_MODULES:
                    raise SandboxValidationError(
                        f"Import of '{alias.name}' is not allowed in sandbox."
                    )
        elif isinstance(node, ast.ImportFrom):
            mod = (node.module or "").split(".")[0]
            if mod not in ALLOWED_MODULES:
                raise SandboxValidationError(
                    f"Import from '{node.module}' is not allowed in sandbox."
                )
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("__") and node.attr.endswith("__"):
                raise SandboxValidationError(
                    f"Access to dunder attribute '{node.attr}' is not allowed."
                )
            if node.attr in BLOCKED_ATTRIBUTES:
                raise SandboxValidationError(
                    f"Access to attribute '{node.attr}' is not allowed in sandbox."
                )
        elif isinstance(node, ast.Name):
            if node.id in BLOCKED_BUILTINS or (
                node.id.startswith("__") and node.id.endswith("__")
            ):
                raise SandboxValidationError(
                    f"Use of '{node.id}' is not allowed in sandbox."
                )


def sandbox_preamble(*, allow_print: bool = True) -> str:
    """Return the shared worker-subprocess preamble with sanitized modules and builtins."""
    print_impl = "print" if allow_print else "lambda *a, **kw: None"
    return f'''
import bisect
import collections
import copy
import heapq
import io
import itertools
import json
import math
import sys
import time
import types

try:
    import resource
    # 512 MB address space cap on POSIX systems
    resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))
except Exception:
    pass

def _sanitize_module(mod):
    ns = types.SimpleNamespace()
    for name in dir(mod):
        if name.startswith("_"):
            continue
        val = getattr(mod, name)
        if isinstance(val, types.ModuleType):
            continue
        setattr(ns, name, val)
    return ns

ALLOWED_MODULES = {{
    "math": _sanitize_module(math),
    "collections": _sanitize_module(collections),
    "heapq": _sanitize_module(heapq),
    "bisect": _sanitize_module(bisect),
    "itertools": _sanitize_module(itertools),
}}

def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    root = name.split(".")[0]
    if root not in ALLOWED_MODULES or level != 0:
        raise ImportError(f"Import of '{{name}}' is blocked by sandbox")
    return ALLOWED_MODULES[root]

SAFE_BUILTINS = {{
    "abs": abs,
    "all": all,
    "any": any,
    "bin": bin,
    "bool": bool,
    "chr": chr,
    "dict": dict,
    "divmod": divmod,
    "enumerate": enumerate,
    "filter": filter,
    "float": float,
    "frozenset": frozenset,
    "hex": hex,
    "int": int,
    "isinstance": isinstance,
    "issubclass": issubclass,
    "len": len,
    "list": list,
    "map": map,
    "max": max,
    "min": min,
    "next": next,
    "oct": oct,
    "ord": ord,
    "pow": pow,
    "print": {print_impl},
    "range": range,
    "repr": repr,
    "reversed": reversed,
    "round": round,
    "set": set,
    "slice": slice,
    "sorted": sorted,
    "str": str,
    "sum": sum,
    "tuple": tuple,
    "zip": zip,
    "True": True,
    "False": False,
    "None": None,
    "ValueError": ValueError,
    "TypeError": TypeError,
    "IndexError": IndexError,
    "KeyError": KeyError,
    "RuntimeError": RuntimeError,
    "StopIteration": StopIteration,
    "ZeroDivisionError": ZeroDivisionError,
    "Exception": Exception,
    "__import__": _safe_import,
}}
'''
