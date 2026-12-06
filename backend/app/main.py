"""FastAPI entrypoint for TimeTravel DSA."""

from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.models import PresetAlgorithm, ProfileRequest, ProfileResponse, TraceRequest, TraceResponse
from app.presets import PRESETS
from app.profiler import run_profile
from app.tracer import run_trace

app = FastAPI(
    title="TimeTravel DSA API",
    version="0.1.0",
    description="Sandboxed sys.settrace execution tracer and empirical complexity profiler.",
)

_DEFAULT_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:3000"]
_raw_origins = os.environ.get("ALLOWED_ORIGINS", "")
ALLOWED_ORIGINS = (
    [origin.strip() for origin in _raw_origins.split(",") if origin.strip()]
    if _raw_origins.strip()
    else _DEFAULT_ORIGINS
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok"}


@app.get("/api/presets", response_model=list[PresetAlgorithm])
def get_presets() -> list[PresetAlgorithm]:
    """Return built-in DSA algorithm presets."""
    return PRESETS


@app.post("/api/trace", response_model=TraceResponse)
def trace_algorithm(req: TraceRequest) -> TraceResponse:
    """Run user Python code in an isolated subprocess and return sys.settrace frames."""
    return run_trace(
        code=req.code,
        func_name=req.func_name,
        inputs=req.inputs,
        max_frames=req.max_frames,
        timeout_seconds=req.timeout_seconds,
    )


@app.post("/api/profile", response_model=ProfileResponse)
def profile_algorithm(req: ProfileRequest) -> ProfileResponse:
    """Profile user Python code across scaling input sizes and classify Big-O."""
    return run_profile(
        code=req.code,
        func_name=req.func_name,
        inputs=req.inputs,
        preset_id=req.preset_id,
        sizes=req.sizes,
        timeout_seconds=req.timeout_seconds,
    )
