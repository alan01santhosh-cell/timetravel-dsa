"""Tests for sandbox import/builtin restrictions and timeout enforcement."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.tracer import run_trace


@pytest.mark.parametrize(
    "blocked_code",
    [
        "import os\ndef f(): return os.getcwd()",
        "import sys\ndef f(): return sys.version",
        "import subprocess\ndef f(): return 1",
        "import socket\ndef f(): return 1",
        "from os import path\ndef f(): return 1",
        "def f(): return open('secret.txt').read()",
        "def f(): return eval('1+1')",
        "def f(): return exec('x=1')",
        "def f(): return __import__('os').getcwd()",
        "def f(): return ().__class__.__bases__[0].__subclasses__()",
        "import typing\ndef f(): return typing.sys",
        'def f(): return "{0.__class__}".format(0)',
        'def f(): return "{0}".format_map({"0": 1})',
    ],
)
def test_sandbox_blocks_dangerous_code(blocked_code: str):
    res = run_trace(code=blocked_code, func_name="f", inputs={})
    assert res.error is not None
    assert res.frames == []


def test_sandbox_allows_safe_stdlib_modules():
    code = """import math
from collections import deque

def f(x):
    q = deque([x])
    return math.isqrt(q.popleft())
"""
    res = run_trace(code=code, func_name="f", inputs={"x": 16})
    assert res.error is None
    assert res.return_value == 4


def test_timeout_enforcement():
    # Single-line C-level loop so step limit is not hit before wall-clock timeout
    code = """def slow_hang():
    return sum(range(10**9))
"""
    res = run_trace(
        code=code,
        func_name="slow_hang",
        inputs={},
        max_frames=5000,
        timeout_seconds=0.5,
    )
    assert res.error is not None
    assert "timed out" in res.error.lower()
    assert res.truncated is True


def test_sandbox_blocks_collections_sys_exposure():
    code = """import collections

def f():
    return collections._sys.version
"""
    res = run_trace(code=code, func_name="f", inputs={})
    assert res.error is not None
    assert "AttributeError" in res.error


def test_top_level_loop_bounded_by_max_frames():
    code = """while True:
    pass

def f():
    return 1
"""
    res = run_trace(code=code, func_name="f", inputs={}, max_frames=50, timeout_seconds=2.5)
    assert res.truncated is True
    assert res.error is None


def test_profile_request_oversized_sizes_returns_422():
    client = TestClient(app)
    base_payload = {
        "code": "def f(arr):\n    return len(arr)\n",
        "func_name": "f",
        "inputs": {"arr": [1, 2, 3]},
    }
    resp_too_many = client.post("/api/profile", json={**base_payload, "sizes": list(range(1, 22))})
    assert resp_too_many.status_code == 422

    resp_too_large = client.post("/api/profile", json={**base_payload, "sizes": [10, 10_001]})
    assert resp_too_large.status_code == 422

    resp_too_small = client.post("/api/profile", json={**base_payload, "sizes": [0, 10]})
    assert resp_too_small.status_code == 422
