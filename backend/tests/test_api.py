"""Integration tests for FastAPI endpoints."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_presets_endpoint():
    resp = client.get("/api/presets")
    assert resp.status_code == 200
    presets = resp.json()
    assert len(presets) >= 6
    ids = {p["id"] for p in presets}
    assert {"binary_search", "quicksort", "mergesort", "two_sum", "bfs", "dfs"}.issubset(ids)


def test_trace_endpoint():
    resp = client.post(
        "/api/trace",
        json={
            "code": "def add(a, b):\n    c = a + b\n    return c\n",
            "func_name": "add",
            "inputs": {"a": 3, "b": 4},
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["error"] is None
    assert data["return_value"] == 7
    assert data["total_steps"] >= 3


def test_profile_endpoint():
    resp = client.post(
        "/api/profile",
        json={
            "code": "def linear_sum(arr):\n    total = 0\n    for x in arr:\n        total += x\n    return total\n",
            "func_name": "linear_sum",
            "inputs": {"arr": [1, 2, 3]},
            "sizes": [10, 50, 100, 500],
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["error"] is None
    assert data["best_fit"] == "O(n)"
    assert data["r_squared"] >= 0.98
