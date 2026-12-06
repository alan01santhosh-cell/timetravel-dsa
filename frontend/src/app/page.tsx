"use client";

import { useEffect, useState } from "react";
import { Play, Activity, Terminal } from "lucide-react";
import { fetchPresets, runProfile, runTrace } from "@/lib/api";
import type {
  PresetAlgorithm,
  ProfileResponse,
  TraceResponse,
} from "@/lib/types";
import { cn } from "@/lib/cn";
import { CodeViewer } from "@/components/CodeViewer";
import { TimelineScrubber } from "@/components/TimelineScrubber";
import { StateInspector } from "@/components/StateInspector";
import { ComplexityChart } from "@/components/ComplexityChart";

export default function HomePage() {
  const [presets, setPresets] = useState<PresetAlgorithm[]>([]);
  const [selectedPresetId, setSelectedPresetId] = useState<string>("binary_search");
  const [funcName, setFuncName] = useState<string>("binary_search");
  const [code, setCode] = useState<string>(
    `def binary_search(arr, target):\n    left = 0\n    right = len(arr) - 1\n    while left <= right:\n        mid = (left + right) // 2\n        if arr[mid] == target:\n            return mid\n        elif arr[mid] < target:\n            left = mid + 1\n        else:\n            right = mid - 1\n    return -1\n`
  );
  const [inputsJson, setInputsJson] = useState<string>(
    JSON.stringify({ arr: [2, 5, 8, 12, 16, 23, 38, 56, 72, 91], target: 23 }, null, 2)
  );
  const [inputError, setInputError] = useState<string | null>(null);

  const [codeMode, setCodeMode] = useState<"edit" | "trace">("edit");
  const [activeTab, setActiveTab] = useState<"trace" | "profile">("trace");

  const [traceResult, setTraceResult] = useState<TraceResponse | null>(null);
  const [traceLoading, setTraceLoading] = useState<boolean>(false);
  const [traceError, setTraceError] = useState<string | null>(null);

  const [currentStep, setCurrentStep] = useState<number>(0);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const [speed, setSpeed] = useState<number>(1);

  const [profileResult, setProfileResult] = useState<ProfileResponse | null>(null);
  const [profileLoading, setProfileLoading] = useState<boolean>(false);

  useEffect(() => {
    let active = true;
    fetchPresets()
      .then((list) => {
        if (!active || list.length === 0) return;
        setPresets(list);
        const initial = list.find((p) => p.id === "binary_search") || list[0];
        setSelectedPresetId(initial.id);
        setFuncName(initial.func_name);
        setCode(initial.code);
        setInputsJson(JSON.stringify(initial.default_inputs, null, 2));
      })
      .catch(() => {
        // Keep default fallback if API is starting up
      });
    return () => {
      active = false;
    };
  }, []);

  const totalSteps = traceResult?.frames.length ?? 0;

  useEffect(() => {
    if (!isPlaying || totalSteps === 0) return;
    const intervalMs = Math.max(40, Math.round(450 / speed));
    const timer = window.setInterval(() => {
      setCurrentStep((prev) => {
        if (prev >= totalSteps - 1) {
          setIsPlaying(false);
          return prev;
        }
        return prev + 1;
      });
    }, intervalMs);
    return () => window.clearInterval(timer);
  }, [isPlaying, speed, totalSteps]);

  function handleSelectPreset(id: string) {
    setSelectedPresetId(id);
    const preset = presets.find((p) => p.id === id);
    if (!preset) return;
    setIsPlaying(false);
    setCodeMode("edit");
    setFuncName(preset.func_name);
    setCode(preset.code);
    setInputsJson(JSON.stringify(preset.default_inputs, null, 2));
    setInputError(null);
    setTraceError(null);
  }

  function parseInputs(): Record<string, unknown> | null {
    try {
      const parsed = JSON.parse(inputsJson);
      if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) {
        setInputError("Inputs must be a JSON object mapping parameter names to values.");
        return null;
      }
      setInputError(null);
      return parsed as Record<string, unknown>;
    } catch (err) {
      setInputError(err instanceof Error ? err.message : "Invalid JSON");
      return null;
    }
  }

  async function handleRunTrace() {
    const parsed = parseInputs();
    if (!parsed) return;

    setIsPlaying(false);
    setTraceLoading(true);
    setTraceError(null);
    setActiveTab("trace");

    try {
      const res = await runTrace({
        code,
        func_name: funcName.trim(),
        inputs: parsed,
        max_frames: 2000,
      });
      setTraceResult(res);
      setCurrentStep(0);
      if (res.error) {
        setTraceError(res.error);
      } else if (res.frames.length > 0) {
        setCodeMode("trace");
      }
    } catch (err) {
      setTraceError(err instanceof Error ? err.message : "Trace request failed");
    } finally {
      setTraceLoading(false);
    }
  }

  async function handleRunProfile() {
    const parsed = parseInputs();
    if (!parsed) return;

    setProfileLoading(true);
    setActiveTab("profile");

    try {
      const currentPreset = presets.find((p) => p.id === selectedPresetId);
      const usePresetId =
        currentPreset && currentPreset.func_name === funcName.trim()
          ? currentPreset.id
          : null;

      const res = await runProfile({
        code,
        func_name: funcName.trim(),
        inputs: parsed,
        preset_id: usePresetId,
        sizes: [10, 50, 100, 500, 1000],
      });
      setProfileResult(res);
    } catch (err) {
      setProfileResult({
        points: [],
        best_fit: "O(1)",
        r_squared: 0,
        fits: [],
        truncated_sizes: false,
        error: err instanceof Error ? err.message : "Profile request failed",
      });
    } finally {
      setProfileLoading(false);
    }
  }

  const currentFrame =
    traceResult && traceResult.frames.length > 0
      ? traceResult.frames[Math.min(currentStep, traceResult.frames.length - 1)]
      : null;

  const cumulativeStdout = traceResult
    ? traceResult.frames
        .slice(0, currentStep + 1)
        .map((f) => f.stdout)
        .join("")
    : "";

  return (
    <div className="flex h-dvh flex-col overflow-hidden bg-zinc-950 text-zinc-100">
      {/* Top Toolbar */}
      <header className="flex h-12 shrink-0 items-center justify-between border-b border-zinc-800 bg-zinc-950 px-4">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <Terminal className="size-4 text-emerald-500" />
            <h1 className="text-sm font-semibold text-balance text-zinc-100">
              TimeTravel DSA
            </h1>
          </div>

          <div className="h-4 w-px bg-zinc-800" />

          <label htmlFor="preset-select" className="sr-only">
            Algorithm Preset
          </label>
          <select
            id="preset-select"
            data-testid="preset-select"
            value={selectedPresetId}
            onChange={(e) => handleSelectPreset(e.target.value)}
            className="h-8 rounded border border-zinc-800 bg-zinc-900 px-2.5 text-xs text-zinc-100 focus:border-emerald-500 focus:outline-none"
          >
            {presets.length === 0 ? (
              <option value="binary_search">Binary Search</option>
            ) : (
              presets.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} ({p.expected_complexity})
                </option>
              ))
            )}
          </select>

          <div className="hidden items-center gap-1.5 sm:flex">
            <span className="text-xs text-zinc-500">fn:</span>
            <input
              type="text"
              aria-label="Target function name"
              data-testid="func-name-input"
              value={funcName}
              onChange={(e) => setFuncName(e.target.value)}
              className="h-8 w-36 rounded border border-zinc-800 bg-zinc-900 px-2 font-mono text-xs text-zinc-100 focus:border-emerald-500 focus:outline-none"
            />
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            data-testid="btn-run-trace"
            disabled={traceLoading}
            onClick={handleRunTrace}
            className="inline-flex h-8 items-center gap-1.5 rounded bg-emerald-600 px-3 text-xs font-medium text-white hover:bg-emerald-500 disabled:opacity-50"
          >
            <Play className="size-3.5" />
            {traceLoading ? "Tracing..." : "Run Trace"}
          </button>
          <button
            type="button"
            data-testid="btn-run-profile"
            disabled={profileLoading}
            onClick={handleRunProfile}
            className="inline-flex h-8 items-center gap-1.5 rounded border border-zinc-700 bg-zinc-900 px-3 text-xs font-medium text-zinc-100 hover:bg-zinc-800 disabled:opacity-50"
          >
            <Activity className="size-3.5 text-amber-400" />
            {profileLoading ? "Profiling..." : "Run Profile"}
          </button>
        </div>
      </header>

      {/* Main Split Workspace */}
      <main className="grid flex-1 min-h-0 grid-cols-1 lg:grid-cols-12">
        {/* Left Pane: Code + JSON Inputs */}
        <section className="flex min-h-0 flex-col border-b border-zinc-800 lg:col-span-5 lg:border-b-0 lg:border-r">
          <CodeViewer
            code={code}
            onChange={(next) => {
              setCode(next);
            }}
            activeLine={currentFrame?.line ?? null}
            activeEvent={currentFrame?.event ?? null}
            mode={codeMode}
            onModeChange={setCodeMode}
            hasTrace={totalSteps > 0}
          />

          <div className="flex h-44 shrink-0 flex-col border-t border-zinc-800 bg-zinc-900/30">
            <div className="flex h-8 shrink-0 items-center justify-between border-b border-zinc-800 px-3">
              <span className="text-xs font-medium text-zinc-400">
                Inputs (JSON kwargs)
              </span>
              {inputError && (
                <span className="truncate text-[11px] text-red-400">
                  {inputError}
                </span>
              )}
            </div>
            <textarea
              aria-label="Algorithm JSON inputs"
              data-testid="inputs-editor"
              value={inputsJson}
              onChange={(e) => setInputsJson(e.target.value)}
              spellCheck={false}
              className="flex-1 resize-none bg-zinc-950 p-3 font-mono text-xs text-zinc-200 focus:outline-none"
            />
          </div>
        </section>

        {/* Right Pane: Execution Trace & Complexity Profiler */}
        <section className="flex min-h-0 flex-col lg:col-span-7">
          <div className="flex h-9 shrink-0 items-center justify-between border-b border-zinc-800 px-4">
            <div className="flex items-center gap-1">
              <button
                type="button"
                data-testid="tab-trace"
                onClick={() => setActiveTab("trace")}
                className={cn(
                  "border-b-2 px-3 py-1.5 text-xs font-medium transition-colors",
                  activeTab === "trace"
                    ? "border-emerald-500 text-zinc-100"
                    : "border-transparent text-zinc-400 hover:text-zinc-200"
                )}
              >
                Execution Trace
              </button>
              <button
                type="button"
                data-testid="tab-profile"
                onClick={() => setActiveTab("profile")}
                className={cn(
                  "border-b-2 px-3 py-1.5 text-xs font-medium transition-colors",
                  activeTab === "profile"
                    ? "border-emerald-500 text-zinc-100"
                    : "border-transparent text-zinc-400 hover:text-zinc-200"
                )}
              >
                Complexity Profiler
              </button>
            </div>

            {traceError && activeTab === "trace" && (
              <span
                data-testid="trace-error"
                className="truncate font-mono text-xs text-red-400"
              >
                {traceError}
              </span>
            )}
          </div>

          {activeTab === "trace" ? (
            <>
              <TimelineScrubber
                currentStep={currentStep}
                totalSteps={totalSteps}
                isPlaying={isPlaying}
                speed={speed}
                truncated={traceResult?.truncated ?? false}
                executionTimeMs={traceResult?.execution_time_ms ?? null}
                onTogglePlay={() => {
                  if (currentStep >= totalSteps - 1) {
                    setCurrentStep(0);
                  }
                  setIsPlaying((p) => !p);
                }}
                onStepBack={() => {
                  setIsPlaying(false);
                  setCurrentStep((s) => Math.max(0, s - 1));
                }}
                onStepForward={() => {
                  setIsPlaying(false);
                  setCurrentStep((s) => Math.min(totalSteps - 1, s + 1));
                }}
                onReset={() => {
                  setIsPlaying(false);
                  setCurrentStep(0);
                }}
                onSeek={(step) => {
                  setIsPlaying(false);
                  setCurrentStep(step);
                }}
                onSpeedChange={setSpeed}
              />
              <StateInspector
                frame={currentFrame}
                cumulativeStdout={cumulativeStdout}
                returnValue={traceResult?.return_value ?? null}
              />
            </>
          ) : (
            <ComplexityChart
              profile={profileResult}
              isLoading={profileLoading}
            />
          )}
        </section>
      </main>
    </div>
  );
}
