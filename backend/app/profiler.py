"""Empirical complexity profiler using scaling inputs and least-squares R² fitting."""

from __future__ import annotations

import json
import math
import subprocess
import sys
from typing import Any

from app.models import ComplexityFit, ProfilePoint, ProfileResponse
from app.sandbox import MINIMAL_ENV, SandboxValidationError, sandbox_preamble, validate_user_code

COMPLEXITY_ORDER: list[str] = ["O(1)", "O(log n)", "O(n)", "O(n log n)", "O(n^2)"]


def _basis_fn(complexity: str, n: int) -> float:
    if complexity == "O(1)":
        return 1.0
    if complexity == "O(log n)":
        return math.log2(max(n, 2))
    if complexity == "O(n)":
        return float(n)
    if complexity == "O(n log n)":
        return float(n) * math.log2(max(n, 2))
    if complexity == "O(n^2)":
        return float(n * n)
    raise ValueError(f"Unknown complexity class: {complexity}")


def fit_complexities(points: list[ProfilePoint]) -> tuple[str, float, list[ComplexityFit]]:
    """Fit measured (n, operations) points against candidate Big-O models via OLS R²."""
    if not points:
        return "O(1)", 0.0, []

    ns = [p.n for p in points]
    ys = [float(p.operations) for p in points]
    m = len(ys)
    mean_y = sum(ys) / m
    ss_tot = sum((y - mean_y) ** 2 for y in ys)
    rel_range = (max(ys) - min(ys)) / max(abs(mean_y), 1.0)

    fits: list[ComplexityFit] = []
    is_constant = ss_tot == 0.0 or rel_range < 0.08

    for comp in COMPLEXITY_ORDER:
        if comp == "O(1)":
            r2 = (
                max(0.0, min(1.0, 1.0 - (ss_tot / max(mean_y**2 * m, 1e-9))))
                if is_constant
                else 0.0
            )
            fits.append(
                ComplexityFit(
                    complexity="O(1)",
                    r_squared=round(r2, 6),
                    scale=0.0,
                    intercept=round(mean_y, 3),
                    predicted=[round(mean_y, 3)] * m,
                )
            )
            continue

        if is_constant:
            fits.append(
                ComplexityFit(
                    complexity=comp,
                    r_squared=0.0,
                    scale=0.0,
                    intercept=round(mean_y, 3),
                    predicted=[round(mean_y, 3)] * m,
                )
            )
            continue

        xs = [_basis_fn(comp, n) for n in ns]
        mean_x = sum(xs) / m
        sxx = sum((x - mean_x) ** 2 for x in xs)
        sxy = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))

        scale = max(0.0, sxy / sxx) if sxx > 0.0 else 0.0
        intercept = mean_y - scale * mean_x
        preds = [scale * x + intercept for x in xs]
        ss_res = sum((y - p) ** 2 for y, p in zip(ys, preds))
        r2 = max(0.0, min(1.0, 1.0 - (ss_res / ss_tot))) if ss_tot > 0.0 else 0.0

        fits.append(
            ComplexityFit(
                complexity=comp,
                r_squared=round(r2, 6),
                scale=round(scale, 6),
                intercept=round(intercept, 3),
                predicted=[round(p, 3) for p in preds],
            )
        )

    if is_constant:
        best = fits[0]
    else:
        # Prefer higher R², with tiny Occam tie-breaker (earlier in COMPLEXITY_ORDER wins ties)
        best = max(fits[1:], key=lambda f: round(f.r_squared, 4))

    return best.complexity, best.r_squared, fits


_PROFILE_WORKER_BODY = r'''
import random

class _OpsLimitExceeded(BaseException):
    pass

def _generate_inputs(base_inputs, func_name, preset_id, n):
    rng = random.Random(42 + n)
    key = preset_id or func_name

    if key == "binary_search":
        return {"arr": [i * 2 for i in range(n)], "target": -1}

    if key in ("quicksort", "mergesort", "bubble_sort"):
        return {"arr": rng.sample(range(n * 10 + 10), n)}

    if key == "two_sum":
        return {"arr": rng.sample(range(n * 10 + 10), n), "target": -1}

    if key in ("bfs", "dfs") or "graph" in base_inputs:
        graph = {str(i): [] for i in range(n)}
        for i in range(n):
            if i + 1 < n:
                graph[str(i)].append(str(i + 1))
            nxt = (i * 2 + 1) % n
            if nxt != i and str(nxt) not in graph[str(i)]:
                graph[str(i)].append(str(nxt))
        return {"graph": graph, "start": "0"}

    # Generic scaling from user's base_inputs
    scaled = copy.deepcopy(base_inputs)
    for k, v in scaled.items():
        if isinstance(v, list):
            if v and isinstance(v[0], str):
                scaled[k] = [f"item_{i}" for i in range(n)]
            else:
                scaled[k] = rng.sample(range(n * 10 + 10), n)
            return scaled
        if isinstance(v, int) and not isinstance(v, bool) and k in ("n", "size", "length", "count"):
            scaled[k] = n
            return scaled
    return scaled

def main():
    payload = json.loads(sys.stdin.read())
    code = payload["code"]
    func_name = payload["func_name"]
    base_inputs = payload["inputs"]
    preset_id = payload.get("preset_id")
    sizes = payload["sizes"]

    env = {"__builtins__": SAFE_BUILTINS}
    compiled = compile(code, "<user_code>", "exec")
    max_ops_per_run = 350_000
    top_ops = 0

    def _exec_trace(frame, event, arg):
        nonlocal top_ops
        if frame.f_code.co_filename != "<user_code>":
            return None
        if event == "line":
            top_ops += 1
            if top_ops > max_ops_per_run:
                sys.settrace(None)
                raise _OpsLimitExceeded()
        return _exec_trace

    try:
        sys.settrace(_exec_trace)
        exec(compiled, env, env)
    except _OpsLimitExceeded:
        sys.settrace(None)
        print(json.dumps({
            "points": [],
            "truncated_sizes": True,
            "error": "Top-level execution exceeded operation limit.",
        }))
        return
    except Exception as exc:
        sys.settrace(None)
        print(json.dumps({
            "points": [],
            "truncated_sizes": False,
            "error": f"{type(exc).__name__}: {exc}",
        }))
        return
    finally:
        sys.settrace(None)

    target_fn = env.get(func_name)
    if not callable(target_fn):
        print(json.dumps({
            "points": [],
            "truncated_sizes": False,
            "error": f"Function '{func_name}' not found or not callable.",
        }))
        return

    points = []
    truncated_sizes = False

    for n in sizes:
        inp_trace = _generate_inputs(base_inputs, func_name, preset_id, n)
        inp_time = copy.deepcopy(inp_trace)

        ops = 0
        def count_trace(frame, event, arg):
            nonlocal ops
            if frame.f_code.co_filename != "<user_code>":
                return None
            if event == "line":
                ops += 1
                if ops > max_ops_per_run:
                    sys.settrace(None)
                    raise _OpsLimitExceeded()
            return count_trace

        try:
            sys.settrace(count_trace)
            target_fn(**inp_trace)
        except _OpsLimitExceeded:
            sys.settrace(None)
            truncated_sizes = True
            break
        except Exception as exc:
            sys.settrace(None)
            print(json.dumps({
                "points": points,
                "truncated_sizes": truncated_sizes,
                "error": f"{type(exc).__name__}: {exc}",
            }))
            return
        finally:
            sys.settrace(None)

        # Measure wall-clock time without settrace overhead
        repeats = 5 if ops < 2000 else 1
        t0 = time.perf_counter_ns()
        for r in range(repeats):
            arg_copy = inp_time if r == repeats - 1 else copy.deepcopy(inp_time)
            target_fn(**arg_copy)
        elapsed_ms = ((time.perf_counter_ns() - t0) / repeats) / 1_000_000.0

        points.append({
            "n": n,
            "operations": ops,
            "time_ms": round(elapsed_ms, 4),
        })

        if elapsed_ms > 300.0:
            truncated_sizes = True
            break

    print(json.dumps({
        "points": points,
        "truncated_sizes": truncated_sizes,
        "error": None,
    }))

if __name__ == "__main__":
    main()
'''

_PROFILE_WORKER_SCRIPT = sandbox_preamble(allow_print=False) + _PROFILE_WORKER_BODY


def run_profile(
    code: str,
    func_name: str,
    inputs: dict[str, Any],
    preset_id: str | None = None,
    sizes: list[int] | None = None,
    timeout_seconds: float = 2.5,
) -> ProfileResponse:
    """Profile user code across scaling input sizes and classify its empirical Big-O."""
    try:
        validate_user_code(code)
    except SandboxValidationError as exc:
        return ProfileResponse(
            points=[],
            best_fit="O(1)",
            r_squared=0.0,
            fits=[],
            truncated_sizes=False,
            error=str(exc),
        )

    target_sizes = sorted(set(s for s in (sizes or [10, 50, 100, 500, 1000]) if s > 0))
    payload = json.dumps(
        {
            "code": code,
            "func_name": func_name,
            "inputs": inputs,
            "preset_id": preset_id,
            "sizes": target_sizes,
        }
    )

    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-c", _PROFILE_WORKER_SCRIPT],
            input=payload,
            text=True,
            capture_output=True,
            timeout=timeout_seconds,
            env=MINIMAL_ENV,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return ProfileResponse(
            points=[],
            best_fit="O(1)",
            r_squared=0.0,
            fits=[],
            truncated_sizes=True,
            error=f"Profiling timed out after {timeout_seconds:.1f}s.",
        )

    if proc.returncode != 0:
        err_msg = proc.stderr.strip() or f"Subprocess exited with code {proc.returncode}"
        return ProfileResponse(
            points=[],
            best_fit="O(1)",
            r_squared=0.0,
            fits=[],
            truncated_sizes=False,
            error=err_msg,
        )

    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        return ProfileResponse(
            points=[],
            best_fit="O(1)",
            r_squared=0.0,
            fits=[],
            truncated_sizes=False,
            error=f"Failed to parse profiler output: {exc}",
        )

    points = [ProfilePoint(**p) for p in data.get("points", [])]
    if data.get("error") and not points:
        return ProfileResponse(
            points=[],
            best_fit="O(1)",
            r_squared=0.0,
            fits=[],
            truncated_sizes=data.get("truncated_sizes", False),
            error=data["error"],
        )

    best_fit, r_squared, fits = fit_complexities(points)
    return ProfileResponse(
        points=points,
        best_fit=best_fit,
        r_squared=r_squared,
        fits=fits,
        truncated_sizes=data.get("truncated_sizes", False),
        error=data.get("error"),
    )
