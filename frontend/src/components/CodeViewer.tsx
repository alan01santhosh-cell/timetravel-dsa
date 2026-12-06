"use client";

import { Pencil, Eye } from "lucide-react";
import { cn } from "@/lib/cn";

interface CodeViewerProps {
  code: string;
  onChange: (next: string) => void;
  activeLine: number | null;
  activeEvent: "call" | "line" | "return" | null;
  mode: "edit" | "trace";
  onModeChange: (mode: "edit" | "trace") => void;
  hasTrace: boolean;
}

export function CodeViewer({
  code,
  onChange,
  activeLine,
  activeEvent,
  mode,
  onModeChange,
  hasTrace,
}: CodeViewerProps) {
  const lines = code.split("\n");

  return (
    <div className="flex flex-1 min-h-0 flex-col bg-zinc-950">
      <div className="flex h-9 shrink-0 items-center justify-between border-b border-zinc-800 px-3">
        <div className="flex items-center gap-2">
          <span className="text-xs font-medium text-zinc-400">
            Python Source
          </span>
          {activeLine !== null && mode === "trace" && (
            <span
              data-testid="active-line-badge"
              className="rounded bg-emerald-500/15 px-1.5 py-0.5 font-mono text-[11px] tabular-nums text-emerald-400"
            >
              L{activeLine} · {activeEvent}
            </span>
          )}
        </div>
        <div className="flex items-center gap-1 rounded border border-zinc-800 bg-zinc-900 p-0.5">
          <button
            type="button"
            onClick={() => onModeChange("edit")}
            className={cn(
              "flex items-center gap-1 rounded px-2 py-0.5 text-xs font-medium transition-colors",
              mode === "edit"
                ? "bg-zinc-800 text-zinc-100"
                : "text-zinc-400 hover:text-zinc-200"
            )}
          >
            <Pencil className="size-3" />
            Edit
          </button>
          <button
            type="button"
            disabled={!hasTrace}
            onClick={() => onModeChange("trace")}
            className={cn(
              "flex items-center gap-1 rounded px-2 py-0.5 text-xs font-medium transition-colors disabled:opacity-40",
              mode === "trace"
                ? "bg-zinc-800 text-zinc-100"
                : "text-zinc-400 hover:text-zinc-200"
            )}
          >
            <Eye className="size-3" />
            Trace
          </button>
        </div>
      </div>

      {mode === "edit" ? (
        <div className="flex flex-1 min-h-0 overflow-hidden">
          <textarea
            aria-label="Python algorithm code"
            data-testid="code-editor"
            value={code}
            onChange={(e) => onChange(e.target.value)}
            spellCheck={false}
            className="h-full w-full resize-none bg-zinc-950 p-3 font-mono text-xs leading-6 text-zinc-100 focus:outline-none"
          />
        </div>
      ) : (
        <div
          data-testid="code-trace-viewer"
          className="flex-1 min-h-0 overflow-auto py-2 font-mono text-xs leading-6"
        >
          {lines.map((lineText, idx) => {
            const lineNum = idx + 1;
            const isActive = activeLine === lineNum;
            return (
              <div
                key={lineNum}
                data-line={lineNum}
                data-active={isActive ? "true" : "false"}
                className={cn(
                  "flex items-start px-3 transition-colors duration-100",
                  isActive
                    ? "bg-emerald-500/15 text-zinc-50 border-l-2 border-emerald-500"
                    : "border-l-2 border-transparent text-zinc-300"
                )}
              >
                <span
                  className={cn(
                    "mr-4 w-7 shrink-0 select-none text-right tabular-nums",
                    isActive ? "text-emerald-400 font-semibold" : "text-zinc-600"
                  )}
                >
                  {lineNum}
                </span>
                <pre className="whitespace-pre">{lineText || " "}</pre>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
