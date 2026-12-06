"""Sandboxed Python execution tracer using sys.settrace in an isolated subprocess."""

from __future__ import annotations

import json
import subprocess
import sys
import time
from typing import Any

from app.models import CallStackFrame, TraceFrame, TraceResponse
from app.sandbox import (
    ALLOWED_MODULES,
    BLOCKED_BUILTINS,
    MINIMAL_ENV,
    SandboxValidationError,
    sandbox_preamble,
    validate_user_code,
)

__all__ = [
    "ALLOWED_MODULES",
    "BLOCKED_BUILTINS",
    "SandboxValidationError",
    "run_trace",
    "validate_user_code",
]


_WORKER_BODY = r'''
class _StepLimitExceeded(BaseException):
    pass

def _serialize_value(val, depth=0):
    if depth > 4:
        return "<max-depth>"
    if val is None or isinstance(val, (bool, int)):
        return val
    if isinstance(val, float):
        if math.isnan(val) or math.isinf(val):
            return str(val)
        return val
    if isinstance(val, str):
        return val if len(val) <= 200 else val[:197] + "..."
    if isinstance(val, (list, tuple, collections.deque)):
        items = list(val)
        limit = 60
        out = [_serialize_value(x, depth + 1) for x in items[:limit]]
        if len(items) > limit:
            out.append(f"...(+{len(items) - limit})")
        return out
    if isinstance(val, (set, frozenset)):
        items = list(val)
        try:
            items = sorted(items)
        except Exception:
            pass
        limit = 40
        out = [_serialize_value(x, depth + 1) for x in items[:limit]]
        if len(items) > limit:
            out.append(f"...(+{len(items) - limit})")
        return out
    if isinstance(val, dict):
        out = {}
        for idx, (k, v) in enumerate(val.items()):
            if idx >= 40:
                out["..."] = f"+{len(val) - 40} keys"
                break
            out[str(k)] = _serialize_value(v, depth + 1)
        return out
    return repr(val)[:120]

def _serialize_locals(f_locals):
    out = {}
    for k, v in f_locals.items():
        if k.startswith("__"):
            continue
        if isinstance(v, (types.FunctionType, types.BuiltinFunctionType, types.ModuleType, type)):
            continue
        out[k] = _serialize_value(v, 0)
    return out

def main():
    payload = json.loads(sys.stdin.read())
    code = payload["code"]
    func_name = payload["func_name"]
    inputs = payload["inputs"]
    max_frames = payload["max_frames"]

    env = {"__builtins__": SAFE_BUILTINS}
    compiled = compile(code, "<user_code>", "exec")

    top_steps = 0
    def _exec_trace(frame, event, arg):
        nonlocal top_steps
        if frame.f_code.co_filename != "<user_code>":
            return None
        if event in ("call", "line", "return"):
            top_steps += 1
            if top_steps > max_frames:
                sys.settrace(None)
                raise _StepLimitExceeded()
        return _exec_trace

    try:
        sys.settrace(_exec_trace)
        exec(compiled, env, env)
    except _StepLimitExceeded:
        sys.settrace(None)
        print(json.dumps({
            "frames": [],
            "return_value": None,
            "stdout": "",
            "total_steps": 0,
            "truncated": True,
            "execution_time_ms": 0.0,
            "error": None,
        }))
        return
    except Exception as exc:
        sys.settrace(None)
        print(json.dumps({
            "frames": [],
            "return_value": None,
            "stdout": "",
            "total_steps": 0,
            "truncated": False,
            "execution_time_ms": 0.0,
            "error": f"{type(exc).__name__}: {exc}",
        }))
        return
    finally:
        sys.settrace(None)

    target_fn = env.get(func_name)
    if not callable(target_fn):
        print(json.dumps({
            "frames": [],
            "return_value": None,
            "stdout": "",
            "total_steps": 0,
            "truncated": False,
            "execution_time_ms": 0.0,
            "error": f"Function '{func_name}' not found or not callable.",
        }))
        return

    frames = []
    truncated = False
    stdout_buf = io.StringIO()
    old_stdout = sys.stdout
    sys.stdout = stdout_buf
    last_stdout_len = 0

    def trace_fn(frame, event, arg):
        nonlocal last_stdout_len, truncated
        if frame.f_code.co_filename != "<user_code>":
            return None
        if event not in ("call", "line", "return"):
            return trace_fn
        if len(frames) >= max_frames:
            truncated = True
            sys.settrace(None)
            raise _StepLimitExceeded()

        cur_out = stdout_buf.getvalue()
        delta = cur_out[last_stdout_len:]
        last_stdout_len = len(cur_out)

        stack = []
        f = frame
        while f is not None:
            if f.f_code.co_filename == "<user_code>":
                stack.append({"func_name": f.f_code.co_name, "line": f.f_lineno})
            f = f.f_back
        stack.reverse()

        loc = _serialize_locals(frame.f_locals)
        if event == "return":
            loc["__return__"] = _serialize_value(arg, 0)

        frames.append({
            "step": len(frames),
            "line": frame.f_lineno,
            "event": event,
            "func_name": frame.f_code.co_name,
            "locals": loc,
            "call_stack": stack,
            "stdout": delta,
        })
        return trace_fn

    ret_val = None
    error = None
    t0 = time.perf_counter_ns()
    try:
        call_inputs = copy.deepcopy(inputs)
        sys.settrace(trace_fn)
        ret_val = target_fn(**call_inputs)
    except _StepLimitExceeded:
        error = None
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    finally:
        sys.settrace(None)
        sys.stdout = old_stdout
    elapsed_ms = (time.perf_counter_ns() - t0) / 1_000_000.0

    print(json.dumps({
        "frames": frames,
        "return_value": _serialize_value(ret_val, 0),
        "stdout": stdout_buf.getvalue(),
        "total_steps": len(frames),
        "truncated": truncated,
        "execution_time_ms": round(elapsed_ms, 3),
        "error": error,
    }))

if __name__ == "__main__":
    main()
'''

_WORKER_SCRIPT = sandbox_preamble(allow_print=True) + _WORKER_BODY


def run_trace(
    code: str,
    func_name: str,
    inputs: dict[str, Any],
    max_frames: int = 2000,
    timeout_seconds: float = 2.5,
) -> TraceResponse:
    """Execute user Python code in an isolated subprocess with sys.settrace."""
    try:
        validate_user_code(code)
    except SandboxValidationError as exc:
        return TraceResponse(
            frames=[],
            return_value=None,
            stdout="",
            total_steps=0,
            truncated=False,
            execution_time_ms=0.0,
            error=str(exc),
        )

    payload = json.dumps(
        {
            "code": code,
            "func_name": func_name,
            "inputs": inputs,
            "max_frames": max_frames,
        }
    )

    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-c", _WORKER_SCRIPT],
            input=payload,
            text=True,
            capture_output=True,
            timeout=timeout_seconds,
            env=MINIMAL_ENV,
            check=False,
        )
    except subprocess.TimeoutExpired:
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        return TraceResponse(
            frames=[],
            return_value=None,
            stdout="",
            total_steps=0,
            truncated=True,
            execution_time_ms=elapsed_ms,
            error=f"Execution timed out after {timeout_seconds:.1f}s.",
        )

    if proc.returncode != 0:
        err_msg = proc.stderr.strip() or f"Subprocess exited with code {proc.returncode}"
        return TraceResponse(
            frames=[],
            return_value=None,
            stdout="",
            total_steps=0,
            truncated=False,
            execution_time_ms=0.0,
            error=err_msg,
        )

    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        return TraceResponse(
            frames=[],
            return_value=None,
            stdout="",
            total_steps=0,
            truncated=False,
            execution_time_ms=0.0,
            error=f"Failed to parse tracer output: {exc}",
        )

    frames = [
        TraceFrame(
            step=f["step"],
            line=f["line"],
            event=f["event"],
            func_name=f["func_name"],
            locals=f["locals"],
            call_stack=[CallStackFrame(**cs) for cs in f["call_stack"]],
            stdout=f.get("stdout", ""),
        )
        for f in data.get("frames", [])
    ]

    return TraceResponse(
        frames=frames,
        return_value=data.get("return_value"),
        stdout=data.get("stdout", ""),
        total_steps=data.get("total_steps", len(frames)),
        truncated=data.get("truncated", False),
        execution_time_ms=data.get("execution_time_ms", 0.0),
        error=data.get("error"),
    )
