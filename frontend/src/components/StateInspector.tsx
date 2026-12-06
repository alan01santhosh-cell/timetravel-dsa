"use client";

import type { TraceFrame } from "@/lib/types";
import { cn } from "@/lib/cn";

interface StateInspectorProps {
  frame: TraceFrame | null;
  cumulativeStdout: string;
  returnValue: unknown;
}

const POINTER_NAMES = new Set([
  "left",
  "right",
  "mid",
  "low",
  "high",
  "i",
  "j",
  "k",
  "pivot",
  "idx",
  "pos",
  "start",
  "end",
  "pi",
]);

function formatValue(val: unknown): string {
  if (val === undefined) return "undefined";
  if (typeof val === "string") return JSON.stringify(val);
  return JSON.stringify(val);
}

export function StateInspector({
  frame,
  cumulativeStdout,
  returnValue,
}: StateInspectorProps) {
  if (!frame) {
    return (
      <div className="flex flex-1 items-center justify-center p-6 text-center text-sm text-zinc-500">
        Click <span className="mx-1 font-medium text-zinc-300">Run Trace</span>{" "}
        to capture real <code className="mx-1 text-emerald-400">sys.settrace</code>{" "}
        execution frames.
      </div>
    );
  }

  const localEntries = Object.entries(frame.locals);

  // Detect array variables & pointer indices directly from traced locals
  const arrayVars = localEntries.filter(
    ([, val]) =>
      Array.isArray(val) &&
      val.length > 0 &&
      val.every((item) => typeof item !== "object" || item === null)
  ) as [string, Array<string | number | boolean | null>][];

  const pointerVars = localEntries.filter(
    ([name, val]) =>
      typeof val === "number" &&
      Number.isInteger(val) &&
      (POINTER_NAMES.has(name) || name.endsWith("_idx"))
  ) as [string, number][];

  return (
    <div className="flex flex-1 min-h-0 flex-col gap-4 overflow-auto p-4">
      {arrayVars.length > 0 && (
        <section aria-label="Array state visualization" className="space-y-3">
          <h3 className="text-xs font-semibold uppercase text-zinc-400">
            Array &amp; Pointer State
          </h3>
          {arrayVars.map(([arrName, arr]) => {
            const numericVals = arr.filter(
              (v): v is number => typeof v === "number"
            );
            const isNumeric = numericVals.length === arr.length;
            const maxAbs = isNumeric
              ? Math.max(...numericVals.map((v) => Math.abs(v)), 1)
              : 1;

            return (
              <div
                key={arrName}
                data-testid={`array-viz-${arrName}`}
                className="rounded-md border border-zinc-800 bg-zinc-900/50 p-3"
              >
                <div className="mb-2 flex items-center justify-between text-xs">
                  <span className="font-mono font-medium text-zinc-200">
                    {arrName}
                  </span>
                  <span className="font-mono tabular-nums text-zinc-500">
                    len={arr.length}
                  </span>
                </div>
                <div className="flex flex-wrap items-end gap-1.5">
                  {arr.map((item, idx) => {
                    const activePointers = pointerVars
                      .filter(([, pVal]) => pVal === idx)
                      .map(([pName]) => pName);
                    const isHighlighted = activePointers.length > 0;
                    const barHeight =
                      isNumeric && typeof item === "number"
                        ? Math.max(8, Math.round((Math.abs(item) / maxAbs) * 44))
                        : 20;

                    return (
                      <div
                        key={idx}
                        className="flex flex-col items-center gap-1"
                      >
                        {isNumeric && (
                          <div className="flex h-12 w-10 items-end justify-center">
                            <div
                              style={{ height: `${barHeight}px` }}
                              className={cn(
                                "w-6 rounded-t transition-colors",
                                isHighlighted
                                  ? "bg-emerald-500"
                                  : "bg-zinc-700"
                              )}
                            />
                          </div>
                        )}
                        <div
                          className={cn(
                            "flex min-w-10 items-center justify-center rounded border px-1.5 py-1 font-mono text-xs tabular-nums",
                            isHighlighted
                              ? "border-emerald-500 bg-emerald-500/15 text-emerald-300 font-semibold"
                              : "border-zinc-800 bg-zinc-950 text-zinc-200"
                          )}
                        >
                          {String(item)}
                        </div>
                        <span className="font-mono text-[10px] tabular-nums text-zinc-500">
                          {idx}
                        </span>
                        {activePointers.length > 0 && (
                          <span className="rounded bg-emerald-500/20 px-1 py-0.5 font-mono text-[10px] text-emerald-300">
                            {activePointers.join(",")}
                          </span>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </section>
      )}

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <section
          aria-label="Local variables"
          data-testid="locals-inspector"
          className="rounded-md border border-zinc-800 bg-zinc-900/50"
        >
          <div className="flex items-center justify-between border-b border-zinc-800 px-3 py-2">
            <h3 className="text-xs font-semibold uppercase text-zinc-400">
              Locals ({frame.func_name})
            </h3>
            {returnValue !== undefined && returnValue !== null && frame.event === "return" && (
              <span className="rounded bg-emerald-500/15 px-1.5 py-0.5 font-mono text-[11px] tabular-nums text-emerald-300">
                return {formatValue(returnValue)}
              </span>
            )}
          </div>
          <div className="divide-y divide-zinc-800/70">
            {localEntries.length === 0 ? (
              <div className="px-3 py-2 text-xs text-zinc-500">
                No local variables in scope.
              </div>
            ) : (
              localEntries.map(([key, val]) => (
                <div
                  key={key}
                  className="flex items-start justify-between gap-3 px-3 py-1.5 font-mono text-xs"
                >
                  <span className="shrink-0 text-zinc-400">{key}</span>
                  <span className="break-all text-right tabular-nums text-zinc-100">
                    {formatValue(val)}
                  </span>
                </div>
              ))
            )}
          </div>
        </section>

        <section
          aria-label="Call stack"
          data-testid="callstack-inspector"
          className="rounded-md border border-zinc-800 bg-zinc-900/50"
        >
          <div className="border-b border-zinc-800 px-3 py-2">
            <h3 className="text-xs font-semibold uppercase text-zinc-400">
              Call Stack (depth {frame.call_stack.length})
            </h3>
          </div>
          <div className="divide-y divide-zinc-800/70">
            {frame.call_stack.map((cs, idx) => (
              <div
                key={`${cs.func_name}-${cs.line}-${idx}`}
                className="flex items-center justify-between px-3 py-1.5 font-mono text-xs"
              >
                <span
                  className={
                    idx === frame.call_stack.length - 1
                      ? "font-semibold text-emerald-400"
                      : "text-zinc-300"
                  }
                >
                  {cs.func_name}()
                </span>
                <span className="tabular-nums text-zinc-500">
                  line {cs.line}
                </span>
              </div>
            ))}
          </div>
        </section>
      </div>

      {cumulativeStdout && (
        <section
          aria-label="Standard output"
          className="rounded-md border border-zinc-800 bg-zinc-900/50"
        >
          <div className="border-b border-zinc-800 px-3 py-2">
            <h3 className="text-xs font-semibold uppercase text-zinc-400">
              Stdout
            </h3>
          </div>
          <pre className="max-h-32 overflow-auto p-3 font-mono text-xs text-zinc-200">
            {cumulativeStdout}
          </pre>
        </section>
      )}
    </div>
  );
}
