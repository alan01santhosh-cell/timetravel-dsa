"""Tests for sys.settrace execution frame capture."""

from app.presets import PRESETS_BY_ID
from app.tracer import run_trace


def test_binary_search_trace_captures_real_frames():
    preset = PRESETS_BY_ID["binary_search"]
    res = run_trace(
        code=preset.code,
        func_name=preset.func_name,
        inputs=preset.default_inputs,
    )
    assert res.error is None
    assert res.return_value == 5
    assert res.total_steps == len(res.frames)
    assert res.total_steps > 5
    assert res.truncated is False

    # First frame should be a call to binary_search
    first = res.frames[0]
    assert first.step == 0
    assert first.event == "call"
    assert first.func_name == "binary_search"
    assert "arr" in first.locals
    assert first.locals["target"] == 23

    # Last frame should be a return event with __return__ == 5
    last = res.frames[-1]
    assert last.event == "return"
    assert last.locals.get("__return__") == 5
    assert last.call_stack[-1].func_name == "binary_search"


def test_recursive_mergesort_captures_call_stack():
    preset = PRESETS_BY_ID["mergesort"]
    res = run_trace(
        code=preset.code,
        func_name=preset.func_name,
        inputs={"arr": [5, 2, 8, 1]},
    )
    assert res.error is None
    assert res.return_value == [1, 2, 5, 8]
    max_depth = max(len(frame.call_stack) for frame in res.frames)
    assert max_depth >= 2


def test_stdout_delta_capture():
    code = """def greet_items(items):
    for x in items:
        print(f"item={x}")
    return len(items)
"""
    res = run_trace(code=code, func_name="greet_items", inputs={"items": [10, 20]})
    assert res.error is None
    assert res.return_value == 2
    assert res.stdout == "item=10\nitem=20\n"
    deltas = [f.stdout for f in res.frames if f.stdout]
    assert deltas == ["item=10\n", "item=20\n"]


def test_max_frames_truncation():
    code = """def count_up(n):
    total = 0
    for i in range(n):
        total += i
    return total
"""
    res = run_trace(code=code, func_name="count_up", inputs={"n": 500}, max_frames=25)
    assert res.truncated is True
    assert res.total_steps == 25
    assert len(res.frames) == 25
