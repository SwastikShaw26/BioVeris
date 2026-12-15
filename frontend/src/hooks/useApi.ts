import { useCallback, useEffect, useRef, useState } from "react";
import * as api from "../lib/api";
import type { ModelInfo, RunConfig, RunRecord } from "../lib/types";

export type Health = "checking" | "online" | "offline";

/** Polls /health so the UI can say whether the backend is reachable. */
export function useHealth(intervalMs = 12_000): Health {
  const [health, setHealth] = useState<Health>("checking");

  useEffect(() => {
    let alive = true;
    const check = async () => {
      try {
        await api.getHealth();
        if (alive) setHealth("online");
      } catch {
        if (alive) setHealth("offline");
      }
    };
    void check();
    const timer = setInterval(check, intervalMs);
    return () => {
      alive = false;
      clearInterval(timer);
    };
  }, [intervalMs]);

  return health;
}

export type ModelsState =
  | { status: "loading" }
  | { status: "ready"; models: ModelInfo[] }
  | { status: "error"; message: string };

/** Loads the model registry whenever the API becomes reachable. */
export function useModels(health: Health): ModelsState {
  const [state, setState] = useState<ModelsState>({ status: "loading" });

  useEffect(() => {
    if (health !== "online") return;
    if (state.status === "ready") return;
    const controller = new AbortController();
    api
      .listModels(controller.signal)
      .then((models) => setState({ status: "ready", models }))
      .catch((err) => {
        if (!controller.signal.aborted) {
          setState({ status: "error", message: api.describeError(err) });
        }
      });
    return () => controller.abort();
  }, [health, state.status]);

  return state;
}

export type RunPhase = "idle" | "submitting" | "queued" | "running" | "failed";

export interface Runner {
  phase: RunPhase;
  busy: boolean;
  error: string | null;
  run: (config: RunConfig, modelName: string) => Promise<void>;
  clearError: () => void;
}

/** Submits a simulation, polls it to completion, and hands back a RunRecord. */
export function useRunner(onDone: (record: RunRecord) => void): Runner {
  const [phase, setPhase] = useState<RunPhase>("idle");
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const onDoneRef = useRef(onDone);
  onDoneRef.current = onDone;

  useEffect(() => () => abortRef.current?.abort(), []);

  const run = useCallback(async (config: RunConfig, modelName: string) => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setError(null);
    setPhase("submitting");
    try {
      const created = await api.createSimulation(config, controller.signal);
      setPhase("queued");
      const result = await api.waitForResult(created.run_id, {
        signal: controller.signal,
        onStatus: (s) => setPhase(s),
      });
      onDoneRef.current({
        ...config,
        runId: created.run_id,
        modelName,
        createdAt: Date.now(),
        hashes: created.config_hashes ?? {},
        result,
      });
      setPhase("idle");
    } catch (err) {
      if (controller.signal.aborted) return;
      setError(api.describeError(err));
      setPhase("failed");
    }
  }, []);

  return {
    phase,
    busy: phase === "submitting" || phase === "queued" || phase === "running",
    error,
    run,
    clearError: () => {
      setError(null);
      setPhase("idle");
    },
  };
}

const STORAGE_KEY = "bioveris.runs.v1";
const MAX_RUNS = 20;

function loadRuns(): RunRecord[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    const parsed = raw ? (JSON.parse(raw) as RunRecord[]) : [];
    return Array.isArray(parsed) ? parsed.filter((r) => r && r.runId && r.result) : [];
  } catch {
    return [];
  }
}

function saveRuns(runs: RunRecord[]) {
  // Results can be large; if storage is full, keep fewer runs rather than fail.
  let keep = runs.length;
  while (keep >= 0) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(runs.slice(0, keep)));
      return;
    } catch {
      if (keep === 0) return;
      keep = Math.floor(keep / 2);
    }
  }
}

/** Run history, kept in this browser (the API has no "list runs" endpoint). */
export function useRuns() {
  const [runs, setRuns] = useState<RunRecord[]>(loadRuns);

  useEffect(() => saveRuns(runs), [runs]);

  const add = useCallback((record: RunRecord) => {
    setRuns((prev) => [record, ...prev.filter((r) => r.runId !== record.runId)].slice(0, MAX_RUNS));
  }, []);

  const patch = useCallback((runId: string, change: Partial<RunRecord>) => {
    setRuns((prev) => prev.map((r) => (r.runId === runId ? { ...r, ...change } : r)));
  }, []);

  const clear = useCallback(() => setRuns([]), []);

  return { runs, add, patch, clear };
}
