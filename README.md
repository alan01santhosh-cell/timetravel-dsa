# TimeTravel DSA — Execution-Trace Algorithm Visualizer & Empirical Complexity Profiler

A local-first engineering tool for stepping through real Python `sys.settrace` execution snapshots and empirically classifying algorithm time complexity (`O(1)`, `O(log n)`, `O(n)`, `O(n log n)`, `O(n^2)`) via least-squares $R^2$ fitting.

## Architecture

```mermaid
flowchart LR
    UI["Next.js App Router UI<br/>(CodeViewer, Scrubber, StateInspector, SVG Chart)"] -->|"POST /api/trace"| API["FastAPI Backend"]
    UI -->|"POST /api/profile"| API
    UI -->|"GET /api/presets"| API
    API -->|"AST Validate + Isolated Subprocess (-I)"| Tracer["sys.settrace Worker<br/>(max 2000 frames, 2.5s timeout)"]
    API -->|"AST Validate + Isolated Subprocess (-I)"| Profiler["Scaling Benchmark Worker<br/>(n = 10..1000, ops + wall ms)"]
    Profiler -->|"OLS R² Fit"| Fitter["Complexity Classifier<br/>O(1), O(log n), O(n), O(n log n), O(n²)"]
```

## Features

- **Real `sys.settrace` Execution Tracer (`/api/trace`)**:
  - Executes user Python code in an isolated subprocess (`python -I`) with AST static validation, restricted builtins/imports (`os`, `sys`, `subprocess`, `socket`, `open`, `eval`, `exec`, dunder escapes blocked), wall-clock timeout (`2.5s`), and frame cap (`2000` frames).
  - Captures `step`, `line`, `event` (`call`/`line`/`return`), `func_name`, safely serialized `locals`, `call_stack`, and `stdout` deltas.
- **Empirical Complexity Profiler (`/api/profile`)**:
  - Runs the target function across scaling input sizes (`n = 10, 50, 100, 500, 1000`, or a safe subset if slow), measuring traced line operations and un-traced wall-clock `time_ms`.
  - Classifies empirical growth against `O(1)`, `O(log n)`, `O(n)`, `O(n log n)`, and `O(n^2)` using ordinary least-squares $R^2$.
- **Interactive Time-Travel UI**:
  - Built-in DSA presets (Binary Search, QuickSort, MergeSort, Bubble Sort, Two Sum, BFS, DFS) + custom Python & JSON inputs.
  - Timeline Scrubber (Play/Pause, Step Back/Forward, Reset, Range Slider, 0.5x–4x Speed).
  - Live Code Viewer with active line highlight, Locals & Call Stack inspector, Array/Pointer visualizer derived from traced `locals`, and SVG Complexity Chart.

## Quick Start

### Single-Command Dev Script

Windows (PowerShell):
```powershell
.\dev.ps1
```

macOS / Linux:
```bash
./dev.sh
```

Then open [http://127.0.0.1:3000](http://127.0.0.1:3000) (API at [http://127.0.0.1:8000](http://127.0.0.1:8000)).

### Docker Compose

```bash
docker compose up --build
```

## Verification & Measured Test Output

### Backend (`pytest`)

```text
cd backend && .\.venv\Scripts\pytest -v
25 passed, 1 warning in 2.02s
```

Covers:
- Real `sys.settrace` frame capture (`step`, `line`, `event`, `func_name`, `locals`, recursive `call_stack`, `stdout` deltas, `max_frames` truncation)
- Sandbox AST & runtime enforcement (blocks `os`, `sys`, `subprocess`, `socket`, `open`, `eval`, `exec`, `__import__`, dunder escapes, and CPU timeouts)
- Empirical complexity fitting accuracy (`O(1)`, `O(log n)`, `O(n)`, `O(n log n)`, `O(n^2)`)
- FastAPI integration endpoints (`/api/health`, `/api/presets`, `/api/trace`, `/api/profile`)

### Frontend Build & Playwright E2E

```text
cd frontend && npm run build
✓ Compiled successfully in 3.4s

cd frontend && npx playwright test
Running 1 test using 1 worker
  ok 1 [chromium] › tests\e2e\timetravel.spec.ts:4:3 › TimeTravel DSA E2E › selects algorithm, runs sys.settrace, scrubs timeline, and profiles complexity (1.4s)
  1 passed (2.6s)
```

