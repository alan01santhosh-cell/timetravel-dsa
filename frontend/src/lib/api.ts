import type { PresetAlgorithm, ProfileResponse, TraceResponse } from "./types";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";

async function postJson<TReq, TRes>(path: string, body: TReq): Promise<TRes> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${path} failed (${res.status}): ${text}`);
  }
  return res.json() as Promise<TRes>;
}

export async function fetchPresets(): Promise<PresetAlgorithm[]> {
  const res = await fetch(`${API_BASE}/api/presets`, { cache: "no-store" });
  if (!res.ok) {
    throw new Error(`Failed to fetch presets (${res.status})`);
  }
  return res.json() as Promise<PresetAlgorithm[]>;
}

export function runTrace(payload: {
  code: string;
  func_name: string;
  inputs: Record<string, unknown>;
  max_frames?: number;
  timeout_seconds?: number;
}): Promise<TraceResponse> {
  return postJson("/api/trace", payload);
}

export function runProfile(payload: {
  code: string;
  func_name: string;
  inputs: Record<string, unknown>;
  preset_id?: string | null;
  sizes?: number[];
}): Promise<ProfileResponse> {
  return postJson("/api/profile", payload);
}
