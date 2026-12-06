"use client";

import { useState } from "react";
import type { ProfileResponse } from "@/lib/types";
import { cn } from "@/lib/cn";

interface ComplexityChartProps {
  profile: ProfileResponse | null;
  isLoading: boolean;
}

export function ComplexityChart({ profile, isLoading }: ComplexityChartProps) {
  const [metric, setMetric] = useState<"operations" | "time_ms">("operations");

  if (isLoading) {
    return (
      <div className="flex flex-1 flex-col gap-3 p-4">
        <div className="h-8 w-48 animate-pulse rounded bg-zinc-800" />
        <div className="h-64 w-full animate-pulse rounded bg-zinc-900" />
      </div>
    );
  }

  if (!profile) {
    return (
      <div className="flex flex-1 items-center justify-center p-6 text-center text-sm text-zinc-500">
        Click <span className="mx-1 font-medium text-zinc-300">Run Profile</span>{" "}
        to measure scaling across input sizes and fit empirical Big-O.
      </div>
    );
  }

  if (profile.error && profile.points.length === 0) {
    return (
      <div className="p-4">
        <div className="rounded border border-red-500/40 bg-red-500/10 p-3 font-mono text-xs text-red-300">
          {profile.error}
        </div>
      </div>
    );
  }

  const points = profile.points;
  const bestFitObj = profile.fits.find(
    (f) => f.complexity === profile.best_fit
  );

  // SVG coordinate system
  const width = 640;
  const height = 260;
  const padL = 56;
  const padR = 20;
  const padT = 20;
  const padB = 36;
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;

  const maxN = Math.max(...points.map((p) => p.n), 1);
  const minN = Math.min(...points.map((p) => p.n), 0);
  const nSpan = Math.max(maxN - minN, 1);

  const rawValues = points.map((p) =>
    metric === "operations" ? p.operations : p.time_ms
  );
  const predictedValues =
    metric === "operations" && bestFitObj ? bestFitObj.predicted : [];
  const maxY = Math.max(...rawValues, ...predictedValues, 1e-6);

  const xPos = (n: number) => padL + ((n - minN) / nSpan) * plotW;
  const yPos = (v: number) => padT + plotH - (Math.max(0, v) / maxY) * plotH;

  const measuredPath = points
    .map((p, idx) => {
      const x = xPos(p.n).toFixed(1);
      const y = yPos(metric === "operations" ? p.operations : p.time_ms).toFixed(1);
      return `${idx === 0 ? "M" : "L"}${x},${y}`;
    })
    .join(" ");

  const fittedPath =
    metric === "operations" && bestFitObj && bestFitObj.predicted.length === points.length
      ? points
          .map((p, idx) => {
            const x = xPos(p.n).toFixed(1);
            const y = yPos(bestFitObj.predicted[idx]).toFixed(1);
            return `${idx === 0 ? "M" : "L"}${x},${y}`;
          })
          .join(" ")
      : "";

  const sortedFits = [...profile.fits].sort((a, b) => b.r_squared - a.r_squared);

  return (
    <div
      data-testid="complexity-panel"
      className="flex flex-1 min-h-0 flex-col gap-4 overflow-auto p-4"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 rounded-md border border-emerald-500/40 bg-emerald-500/10 px-3 py-1.5">
            <span className="text-xs text-zinc-400">Empirical Fit</span>
            <span
              data-testid="best-fit-badge"
              className="font-mono text-sm font-semibold text-emerald-400"
            >
              {profile.best_fit}
            </span>
          </div>
          <div className="rounded-md border border-zinc-800 bg-zinc-900 px-3 py-1.5 font-mono text-xs tabular-nums text-zinc-200">
            R² = {profile.r_squared.toFixed(4)}
          </div>
          {profile.truncated_sizes && (
            <span className="rounded bg-amber-500/15 px-2 py-1 text-xs text-amber-300">
              Stopped early (step/time budget)
            </span>
          )}
        </div>

        <div className="flex items-center gap-1 rounded border border-zinc-800 bg-zinc-900 p-0.5 text-xs">
          <button
            type="button"
            onClick={() => setMetric("operations")}
            className={cn(
              "rounded px-2.5 py-1 font-medium transition-colors",
              metric === "operations"
                ? "bg-zinc-800 text-zinc-100"
                : "text-zinc-400 hover:text-zinc-200"
            )}
          >
            Operations
          </button>
          <button
            type="button"
            onClick={() => setMetric("time_ms")}
            className={cn(
              "rounded px-2.5 py-1 font-medium transition-colors",
              metric === "time_ms"
                ? "bg-zinc-800 text-zinc-100"
                : "text-zinc-400 hover:text-zinc-200"
            )}
          >
            Time (ms)
          </button>
        </div>
      </div>

      <div className="rounded-md border border-zinc-800 bg-zinc-900/40 p-3">
        <svg
          data-testid="complexity-svg"
          viewBox={`0 0 ${width} ${height}`}
          className="h-60 w-full overflow-visible"
          role="img"
          aria-label="Empirical complexity scaling chart"
        >
          {/* Horizontal grid lines */}
          {[0, 0.25, 0.5, 0.75, 1].map((t) => {
            const y = padT + plotH * (1 - t);
            const val = maxY * t;
            return (
              <g key={t}>
                <line
                  x1={padL}
                  y1={y}
                  x2={width - padR}
                  y2={y}
                  stroke="#27272a"
                  strokeDasharray="3 3"
                />
                <text
                  x={padL - 8}
                  y={y + 4}
                  textAnchor="end"
                  className="fill-zinc-500 font-mono text-[10px] tabular-nums"
                >
                  {metric === "operations"
                    ? Math.round(val).toLocaleString()
                    : val.toFixed(2)}
                </text>
              </g>
            );
          })}

          {/* Axes */}
          <line
            x1={padL}
            y1={padT}
            x2={padL}
            y2={padT + plotH}
            stroke="#3f3f46"
          />
          <line
            x1={padL}
            y1={padT + plotH}
            x2={width - padR}
            y2={padT + plotH}
            stroke="#3f3f46"
          />

          {/* Fitted curve (dashed amber) */}
          {fittedPath && (
            <path
              d={fittedPath}
              fill="none"
              stroke="#f59e0b"
              strokeWidth={1.75}
              strokeDasharray="5 4"
            />
          )}

          {/* Measured curve (solid emerald) */}
          {measuredPath && (
            <path
              d={measuredPath}
              fill="none"
              stroke="#10b981"
              strokeWidth={2}
            />
          )}

          {/* Points & X-axis labels */}
          {points.map((p) => {
            const cx = xPos(p.n);
            const cy = yPos(metric === "operations" ? p.operations : p.time_ms);
            return (
              <g key={p.n}>
                <circle
                  cx={cx}
                  cy={cy}
                  r={4}
                  className="fill-emerald-400 stroke-zinc-950"
                  strokeWidth={1.5}
                />
                <text
                  x={cx}
                  y={padT + plotH + 16}
                  textAnchor="middle"
                  className="fill-zinc-400 font-mono text-[10px] tabular-nums"
                >
                  {p.n}
                </text>
              </g>
            );
          })}

          <text
            x={padL + plotW / 2}
            y={height - 4}
            textAnchor="middle"
            className="fill-zinc-500 text-[10px]"
          >
            Input Size (n)
          </text>
        </svg>

        <div className="mt-2 flex items-center gap-4 text-[11px] text-zinc-400">
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-0.5 w-4 bg-emerald-500" />
            Measured ({metric === "operations" ? "traced lines" : "wall ms"})
          </span>
          {metric === "operations" && (
            <span className="flex items-center gap-1.5">
              <span className="inline-block h-0.5 w-4 border-t-2 border-dashed border-amber-500" />
              Least-squares {profile.best_fit}
            </span>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-md border border-zinc-800 bg-zinc-900/50">
          <div className="border-b border-zinc-800 px-3 py-2">
            <h3 className="text-xs font-semibold uppercase text-zinc-400">
              Model R² Comparison
            </h3>
          </div>
          <div className="divide-y divide-zinc-800/70">
            {sortedFits.map((fit) => (
              <div
                key={fit.complexity}
                className="flex items-center justify-between px-3 py-1.5 font-mono text-xs"
              >
                <span
                  className={
                    fit.complexity === profile.best_fit
                      ? "font-semibold text-emerald-400"
                      : "text-zinc-300"
                  }
                >
                  {fit.complexity}
                </span>
                <span className="tabular-nums text-zinc-200">
                  R² = {fit.r_squared.toFixed(4)}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-md border border-zinc-800 bg-zinc-900/50">
          <div className="border-b border-zinc-800 px-3 py-2">
            <h3 className="text-xs font-semibold uppercase text-zinc-400">
              Measured Samples
            </h3>
          </div>
          <table className="w-full font-mono text-xs">
            <thead>
              <tr className="border-b border-zinc-800 text-zinc-500">
                <th className="px-3 py-1.5 text-left font-medium">n</th>
                <th className="px-3 py-1.5 text-right font-medium">Ops</th>
                <th className="px-3 py-1.5 text-right font-medium">Time (ms)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-zinc-800/70">
              {points.map((p) => (
                <tr key={p.n}>
                  <td className="px-3 py-1.5 tabular-nums text-zinc-200">
                    {p.n}
                  </td>
                  <td className="px-3 py-1.5 text-right tabular-nums text-zinc-200">
                    {p.operations.toLocaleString()}
                  </td>
                  <td className="px-3 py-1.5 text-right tabular-nums text-zinc-400">
                    {p.time_ms.toFixed(3)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
