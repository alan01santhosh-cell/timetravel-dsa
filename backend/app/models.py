"""Pydantic models for TimeTravel DSA API."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator


class PresetAlgorithm(BaseModel):
    """Built-in DSA algorithm preset."""

    id: str
    name: str
    category: str
    expected_complexity: str
    description: str
    func_name: str
    code: str
    default_inputs: dict[str, Any]


class TraceRequest(BaseModel):
    """Request payload for /api/trace."""

    code: str = Field(..., min_length=1, max_length=20000)
    func_name: str = Field(..., min_length=1, max_length=128)
    inputs: dict[str, Any] = Field(default_factory=dict)
    max_frames: int = Field(default=2000, ge=10, le=5000)
    timeout_seconds: float = Field(default=2.5, ge=0.2, le=10.0)


class CallStackFrame(BaseModel):
    """Single frame in the call stack."""

    func_name: str
    line: int


class TraceFrame(BaseModel):
    """Single execution snapshot captured via sys.settrace."""

    step: int
    line: int
    event: Literal["call", "line", "return"]
    func_name: str
    locals: dict[str, Any]
    call_stack: list[CallStackFrame]
    stdout: str = ""


class TraceResponse(BaseModel):
    """Response payload for /api/trace."""

    frames: list[TraceFrame]
    return_value: Any = None
    stdout: str = ""
    total_steps: int
    truncated: bool = False
    execution_time_ms: float
    error: str | None = None


class ProfileRequest(BaseModel):
    """Request payload for /api/profile."""

    code: str = Field(..., min_length=1, max_length=20000)
    func_name: str = Field(..., min_length=1, max_length=128)
    inputs: dict[str, Any] = Field(default_factory=dict)
    preset_id: str | None = None
    sizes: list[int] = Field(
        default_factory=lambda: [10, 50, 100, 500, 1000],
        max_length=20,
    )
    timeout_seconds: float = Field(default=2.5, ge=0.2, le=10.0)

    @field_validator("sizes")
    @classmethod
    def validate_sizes(cls, v: list[int]) -> list[int]:
        """Ensure every profiling input size is within [1, 10_000]."""
        for s in v:
            if s < 1 or s > 10_000:
                raise ValueError("Each size in 'sizes' must be between 1 and 10000.")
        return v


class ProfilePoint(BaseModel):
    """Measured execution cost for a single input size n."""

    n: int
    operations: int
    time_ms: float


class ComplexityFit(BaseModel):
    """Least-squares fit result for a candidate Big-O class."""

    complexity: str
    r_squared: float
    scale: float
    intercept: float
    predicted: list[float]


class ProfileResponse(BaseModel):
    """Response payload for /api/profile."""

    points: list[ProfilePoint]
    best_fit: str
    r_squared: float
    fits: list[ComplexityFit]
    truncated_sizes: bool = False
    error: str | None = None
