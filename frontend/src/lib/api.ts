import type {
  ConfigHashes,
  Explanation,
  ModelInfo,
  ReplayReport,
  RunConfig,
  SimulationResult,
} from "./types";

/** Base URL of the FastAPI backend. Override with VITE_API_URL. */
export const API_BASE: string =
  (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "") ||
  (import.meta.env.PROD ? "" : "http://localhost:8000");

/** The server answered with an error status. `message` is FastAPI's `detail`. */
export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

/** The server could not be reached, or did not answer in time. */
export class NetworkError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "NetworkError";
  }
}

interface RequestOptions extends Omit<RequestInit, "signal"> {
  signal?: AbortSignal;
  timeoutMs?: number;
}

function detailToString(detail: unknown): string | null {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    // FastAPI validation errors: [{ loc: [...], msg: "..." }]
    return detail
      .map((d) => {
        const item = d as { loc?: unknown[]; msg?: string };
        const where = Array.isArray(item.loc) ? item.loc.slice(1).join(".") : "";
        return where ? `${where}: ${item.msg ?? "invalid"}` : (item.msg ?? "invalid");
      })
      .join("; ");
  }
  return null;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { signal, timeoutMs = 20_000, headers, body, ...rest } = options;

  const controller = new AbortController();
  const forwardAbort = () => controller.abort();
  signal?.addEventListener("abort", forwardAbort);
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...rest,
      body,
      signal: controller.signal,
      headers: {
        Accept: "application/json",
        ...(body ? { "Content-Type": "application/json" } : {}),
        ...headers,
      },
    });
  } catch (err) {
    if (signal?.aborted) throw err; // the caller cancelled; let it handle that
    throw new NetworkError(
      controller.signal.aborted
        ? `The API at ${API_BASE || "this site"} did not answer within ${Math.round(timeoutMs / 1000)} seconds.`
        : `Can't reach the BioVeris API at ${API_BASE}.`,
    );
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener("abort", forwardAbort);
  }

  const text = await res.text();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = null;
    }
  }

  if (!res.ok) {
    const detail = detailToString((data as { detail?: unknown } | null)?.detail);
    throw new ApiError(res.status, detail ?? (res.statusText || `Request failed (${res.status})`));
  }
  return data as T;
}

export function getHealth(signal?: AbortSignal) {
  return request<{ status: string; service: string; version: string }>("/health", {
    signal,
    timeoutMs: 5_000,
  });
}

export function listModels(signal?: AbortSignal) {
  return request<ModelInfo[]>("/api/v1/models", { signal });
}

export function createSimulation(config: RunConfig, signal?: AbortSignal) {
  // The backend takes model_id / t_final / steps as query parameters and the
  // parameter overrides as the raw JSON body.
  const query = new URLSearchParams({
    model_id: config.modelId,
    t_final: String(config.tFinal),
    steps: String(config.steps),
  });
  return request<{ status: string; run_id: string; config_hashes: ConfigHashes }>(
    `/api/v1/simulations?${query}`,
    { method: "POST", body: JSON.stringify(config.overrides), signal },
  );
}

export type PollResult =
  | { status: "queued" | "running" }
  | { status: "completed"; result: SimulationResult }
  | { status: "failed"; error: string };

export async function getSimulation(runId: string, signal?: AbortSignal): Promise<PollResult> {
  try {
    const data = await request<{ status: string; result?: SimulationResult }>(
      `/api/v1/simulations/${encodeURIComponent(runId)}`,
      { signal },
    );
    if (data.status === "completed" && data.result) {
      return { status: "completed", result: data.result };
    }
    return { status: data.status === "running" ? "running" : "queued" };
  } catch (err) {
    // A failed job is reported as HTTP 422 with the reason in `detail`.
    if (err instanceof ApiError && err.status === 422) {
      return { status: "failed", error: err.message.replace(/^Job '[^']+' failed:\s*/, "") };
    }
    throw err;
  }
}

/** Poll until the job completes or fails. Throws on failure, timeout or cancel. */
export async function waitForResult(
  runId: string,
  opts: { signal?: AbortSignal; onStatus?: (s: "queued" | "running") => void; timeoutMs?: number } = {},
): Promise<SimulationResult> {
  const { signal, onStatus, timeoutMs = 120_000 } = opts;
  const deadline = Date.now() + timeoutMs;
  let delay = 300;
  while (Date.now() < deadline) {
    const poll = await getSimulation(runId, signal);
    if (poll.status === "completed") return poll.result;
    if (poll.status === "failed") throw new Error(`The simulation failed: ${poll.error}`);
    onStatus?.(poll.status);
    await new Promise((r) => setTimeout(r, delay));
    delay = Math.min(delay * 1.4, 1_200);
  }
  throw new Error("The simulation is taking longer than two minutes. Try fewer output points.");
}

export function explainRun(runId: string, signal?: AbortSignal) {
  return request<Explanation>(`/api/v1/simulations/${encodeURIComponent(runId)}/explain`, {
    method: "POST",
    body: "{}",
    signal,
    timeoutMs: 45_000, // an optional LLM provider can be slow
  });
}

export function replayRun(runId: string, tolerance: number, signal?: AbortSignal) {
  const query = new URLSearchParams({ tolerance: String(tolerance) });
  return request<ReplayReport>(
    `/api/v1/simulations/${encodeURIComponent(runId)}/replay?${query}`,
    { method: "POST", signal, timeoutMs: 45_000 },
  );
}

/** Turn any thrown value into a message that says what to do next. */
export function describeError(err: unknown): string {
  if (err instanceof NetworkError) {
    return `${err.message} Start the backend with "python -m uvicorn backend.main:app --port 8000", then try again.`;
  }
  if (err instanceof ApiError) return err.message;
  if (err instanceof Error) return err.message;
  return "Something went wrong.";
}
