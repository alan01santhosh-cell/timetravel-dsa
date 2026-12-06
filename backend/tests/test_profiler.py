"""Tests for empirical complexity profiler and least-squares R² fitting."""

import math

from app.models import ProfilePoint
from app.presets import PRESETS_BY_ID
from app.profiler import fit_complexities, run_profile


def test_fit_complexities_synthetic_models():
    ns = [10, 50, 100, 500, 1000]

    # O(1)
    pts_1 = [ProfilePoint(n=n, operations=12, time_ms=0.01) for n in ns]
    best_1, r2_1, _ = fit_complexities(pts_1)
    assert best_1 == "O(1)"
    assert r2_1 >= 0.99

    # O(log n)
    pts_log = [ProfilePoint(n=n, operations=int(5 * math.log2(n) + 3), time_ms=0.02) for n in ns]
    best_log, r2_log, _ = fit_complexities(pts_log)
    assert best_log == "O(log n)"
    assert r2_log >= 0.98

    # O(n)
    pts_n = [ProfilePoint(n=n, operations=4 * n + 5, time_ms=0.1) for n in ns]
    best_n, r2_n, _ = fit_complexities(pts_n)
    assert best_n == "O(n)"
    assert r2_n >= 0.99

    # O(n log n)
    pts_nlogn = [ProfilePoint(n=n, operations=int(3 * n * math.log2(n) + 10), time_ms=0.5) for n in ns]
    best_nlogn, r2_nlogn, _ = fit_complexities(pts_nlogn)
    assert best_nlogn == "O(n log n)"
    assert r2_nlogn >= 0.99

    # O(n^2)
    pts_n2 = [ProfilePoint(n=n, operations=2 * n * n + 3 * n, time_ms=1.0) for n in ns]
    best_n2, r2_n2, _ = fit_complexities(pts_n2)
    assert best_n2 == "O(n^2)"
    assert r2_n2 >= 0.99


def test_real_profile_o_1():
    code = """def get_first(arr):
    if not arr:
        return None
    x = arr[0]
    return x
"""
    res = run_profile(
        code=code,
        func_name="get_first",
        inputs={"arr": [1, 2, 3]},
        sizes=[10, 50, 100, 500, 1000],
    )
    assert res.error is None
    assert res.best_fit == "O(1)"
    assert res.r_squared >= 0.95


def test_real_profile_o_n_two_sum():
    preset = PRESETS_BY_ID["two_sum"]
    res = run_profile(
        code=preset.code,
        func_name=preset.func_name,
        inputs=preset.default_inputs,
        preset_id=preset.id,
        sizes=[10, 50, 100, 500, 1000],
    )
    assert res.error is None
    assert res.best_fit == "O(n)"
    assert res.r_squared >= 0.98


def test_real_profile_o_n_log_n_mergesort():
    preset = PRESETS_BY_ID["mergesort"]
    res = run_profile(
        code=preset.code,
        func_name=preset.func_name,
        inputs=preset.default_inputs,
        preset_id=preset.id,
        sizes=[10, 50, 100, 500, 1000],
    )
    assert res.error is None
    assert res.best_fit == "O(n log n)"
    assert res.r_squared >= 0.98


def test_real_profile_o_n_squared_bubble_sort():
    preset = PRESETS_BY_ID["bubble_sort"]
    res = run_profile(
        code=preset.code,
        func_name=preset.func_name,
        inputs=preset.default_inputs,
        preset_id=preset.id,
        sizes=[10, 50, 100, 250, 500],
    )
    assert res.error is None
    assert res.best_fit == "O(n^2)"
    assert res.r_squared >= 0.98


def test_real_profile_o_log_n_binary_search():
    preset = PRESETS_BY_ID["binary_search"]
    res = run_profile(
        code=preset.code,
        func_name=preset.func_name,
        inputs=preset.default_inputs,
        preset_id=preset.id,
        sizes=[16, 64, 256, 1024, 4096, 8192],
    )
    assert res.error is None
    assert res.best_fit == "O(log n)"
    assert res.r_squared >= 0.95
