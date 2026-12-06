export interface PresetAlgorithm {
  id: string;
  name: string;
  category: string;
  expected_complexity: string;
  description: string;
  func_name: string;
  code: string;
  default_inputs: Record<string, unknown>;
}

export interface CallStackFrame {
  func_name: string;
  line: number;
}

export interface TraceFrame {
  step: number;
  line: number;
  event: "call" | "line" | "return";
  func_name: string;
  locals: Record<string, unknown>;
  call_stack: CallStackFrame[];
  stdout: string;
}

export interface TraceResponse {
  frames: TraceFrame[];
  return_value: unknown;
  stdout: string;
  total_steps: number;
  truncated: boolean;
  execution_time_ms: number;
  error: string | null;
}

export interface ProfilePoint {
  n: number;
  operations: number;
  time_ms: number;
}

export interface ComplexityFit {
  complexity: string;
  r_squared: number;
  scale: number;
  intercept: number;
  predicted: number[];
}

export interface ProfileResponse {
  points: ProfilePoint[];
  best_fit: string;
  r_squared: number;
  fits: ComplexityFit[];
  truncated_sizes: boolean;
  error: string | null;
}
