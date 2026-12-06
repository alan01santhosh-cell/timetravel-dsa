"use client";

import {
  Play,
  Pause,
  SkipBack,
  SkipForward,
  RotateCcw,
} from "lucide-react";

interface TimelineScrubberProps {
  currentStep: number;
  totalSteps: number;
  isPlaying: boolean;
  speed: number;
  truncated: boolean;
  executionTimeMs: number | null;
  onTogglePlay: () => void;
  onStepBack: () => void;
  onStepForward: () => void;
  onReset: () => void;
  onSeek: (step: number) => void;
  onSpeedChange: (speed: number) => void;
}

const SPEEDS = [0.5, 1, 2, 4];

export function TimelineScrubber({
  currentStep,
  totalSteps,
  isPlaying,
  speed,
  truncated,
  executionTimeMs,
  onTogglePlay,
  onStepBack,
  onStepForward,
  onReset,
  onSeek,
  onSpeedChange,
}: TimelineScrubberProps) {
  const maxStep = Math.max(totalSteps - 1, 0);
  const disabled = totalSteps === 0;

  return (
    <div className="flex flex-col gap-2 border-b border-zinc-800 bg-zinc-900/60 px-4 py-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            aria-label="Reset to step 0"
            data-testid="btn-reset"
            disabled={disabled || currentStep === 0}
            onClick={onReset}
            className="inline-flex size-8 items-center justify-center rounded border border-zinc-800 bg-zinc-900 text-zinc-200 hover:bg-zinc-800 disabled:opacity-40"
          >
            <RotateCcw className="size-3.5" />
          </button>
          <button
            type="button"
            aria-label="Step back"
            data-testid="btn-step-back"
            disabled={disabled || currentStep === 0}
            onClick={onStepBack}
            className="inline-flex size-8 items-center justify-center rounded border border-zinc-800 bg-zinc-900 text-zinc-200 hover:bg-zinc-800 disabled:opacity-40"
          >
            <SkipBack className="size-3.5" />
          </button>
          <button
            type="button"
            aria-label={isPlaying ? "Pause execution" : "Play execution"}
            data-testid="btn-play-pause"
            disabled={disabled}
            onClick={onTogglePlay}
            className="inline-flex h-8 items-center gap-1.5 rounded bg-emerald-600 px-3 text-xs font-medium text-white hover:bg-emerald-500 disabled:opacity-40"
          >
            {isPlaying ? (
              <>
                <Pause className="size-3.5" />
                Pause
              </>
            ) : (
              <>
                <Play className="size-3.5" />
                Play
              </>
            )}
          </button>
          <button
            type="button"
            aria-label="Step forward"
            data-testid="btn-step-forward"
            disabled={disabled || currentStep >= maxStep}
            onClick={onStepForward}
            className="inline-flex size-8 items-center justify-center rounded border border-zinc-800 bg-zinc-900 text-zinc-200 hover:bg-zinc-800 disabled:opacity-40"
          >
            <SkipForward className="size-3.5" />
          </button>
        </div>

        <div className="flex items-center gap-3 text-xs">
          <div className="flex items-center gap-1">
            <span className="text-zinc-500">Speed</span>
            {SPEEDS.map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => onSpeedChange(s)}
                className={`rounded px-1.5 py-0.5 font-mono text-[11px] tabular-nums transition-colors ${
                  speed === s
                    ? "bg-zinc-700 text-zinc-100"
                    : "text-zinc-400 hover:text-zinc-200"
                }`}
              >
                {s}x
              </button>
            ))}
          </div>

          <span
            data-testid="step-counter"
            className="font-mono text-xs tabular-nums text-zinc-200"
          >
            Step {totalSteps > 0 ? currentStep + 1 : 0} / {totalSteps}
          </span>

          {executionTimeMs !== null && (
            <span className="font-mono text-[11px] tabular-nums text-zinc-400">
              {executionTimeMs.toFixed(2)} ms
            </span>
          )}

          {truncated && (
            <span className="rounded bg-amber-500/15 px-1.5 py-0.5 text-[11px] text-amber-300">
              Truncated
            </span>
          )}
        </div>
      </div>

      <input
        type="range"
        aria-label="Execution timeline scrubber"
        data-testid="timeline-slider"
        min={0}
        max={maxStep}
        value={currentStep}
        disabled={disabled}
        onChange={(e) => onSeek(Number(e.target.value))}
        className="h-1.5 w-full cursor-pointer accent-emerald-500 disabled:cursor-not-allowed disabled:opacity-40"
      />
    </div>
  );
}
