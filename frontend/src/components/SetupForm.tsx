import { useEffect, useMemo, useState, type FormEvent } from "react";
import { API_BASE } from "../lib/api";
import type { Health, ModelsState, Runner } from "../hooks/useApi";

const PHASE_TEXT = {
  submitting: "Sending the run to the API.",
  queued: "Queued. Waiting for the worker.",
  running: "Running the simulation.",
} as const;

interface Props {
  modelsState: ModelsState;
  health: Health;
  runner: Runner;
}

const LIMITS = { tMax: 1000, stepsMin: 2, stepsMax: 2000 };

export default function SetupForm({ modelsState, health, runner }: Props) {
  const models = modelsState.status === "ready" ? modelsState.models : [];
  const [modelId, setModelId] = useState("");
  const [tFinal, setTFinal] = useState("20");
  const [steps, setSteps] = useState("100");
  const [params, setParams] = useState<Record<string, string>>({});
  const [attempted, setAttempted] = useState(false);

  useEffect(() => {
    if (!modelId && models[0]) setModelId(models[0].model_id);
  }, [models, modelId]);

  const model = models.find((m) => m.model_id === modelId);
  const paramNames = Object.keys(model?.parameters ?? {});

  const errors = useMemo(() => {
    const e: { tFinal?: string; steps?: string; params: Record<string, string> } = { params: {} };
    const t = Number(tFinal);
    if (tFinal.trim() === "" || !Number.isFinite(t) || t <= 0) e.tFinal = "Enter a time span greater than 0.";
    else if (t > LIMITS.tMax) e.tFinal = `Use ${LIMITS.tMax.toLocaleString()} or less.`;
    const s = Number(steps);
    if (steps.trim() === "" || !Number.isInteger(s) || s < LIMITS.stepsMin)
      e.steps = `Enter a whole number, ${LIMITS.stepsMin} or more.`;
    else if (s > LIMITS.stepsMax) e.steps = `Use ${LIMITS.stepsMax.toLocaleString()} or fewer.`;
    for (const name of paramNames) {
      const raw = (params[name] ?? "").trim();
      if (raw === "") continue;
      const v = Number(raw);
      const spec = model?.parameters[name];
      if (!Number.isFinite(v)) e.params[name] = "Enter a number.";
      else if (spec?.min !== undefined && v < spec.min) e.params[name] = `Use ${spec.min} or more.`;
      else if (spec?.max !== undefined && v > spec.max) e.params[name] = `Use ${spec.max} or less.`;
    }
    return e;
  }, [tFinal, steps, params, paramNames.join("|"), model]); // eslint-disable-line react-hooks/exhaustive-deps

  const valid = !errors.tFinal && !errors.steps && Object.keys(errors.params).length === 0;

  function submit(ev: FormEvent) {
    ev.preventDefault();
    setAttempted(true);
    if (!valid || !model || runner.busy) return;
    const overrides: Record<string, number> = {};
    for (const name of paramNames) {
      const raw = (params[name] ?? "").trim();
      if (raw !== "") overrides[name] = Number(raw);
    }
    void runner.run({ modelId: model.model_id, tFinal: Number(tFinal), steps: Number(steps), overrides }, model.name);
  }

  const show = (msg?: string) => (attempted ? msg : undefined);

  return (
    <form className="setup" onSubmit={submit} noValidate aria-label="Simulation setup">
      <h3 className="panel-title">Setup</h3>

      {health === "offline" && (
        <p className="callout callout--warn" role="alert">
          The API at <code>{API_BASE}</code> is not reachable. Start it with{" "}
          <code>python -m uvicorn backend.main:app --port 8000</code>.
        </p>
      )}
      {modelsState.status === "error" && health !== "offline" && (
        <p className="callout callout--bad" role="alert">
          {modelsState.message}
        </p>
      )}

      <div className="field">
        <label htmlFor="model">Model</label>
        <select
          id="model"
          value={modelId}
          onChange={(e) => {
            setModelId(e.target.value);
            setParams({});
          }}
          disabled={models.length === 0 || runner.busy}
        >
          {models.length === 0 && <option value="">{modelsState.status === "loading" ? "Loading models" : "No models available"}</option>}
          {models.map((m) => (
            <option key={m.model_id} value={m.model_id}>
              {m.name}
            </option>
          ))}
        </select>
        {model && (
          <p className="hint">
            {model.description} <span className="mono">{model.model_id} · v{model.version}</span>
          </p>
        )}
      </div>

      <div className="field">
        <label htmlFor="tfinal">Time span</label>
        <input
          id="tfinal"
          type="number"
          inputMode="decimal"
          step="any"
          value={tFinal}
          onChange={(e) => setTFinal(e.target.value)}
          aria-invalid={Boolean(show(errors.tFinal))}
          aria-describedby="tfinal-msg"
          disabled={runner.busy}
        />
        <p id="tfinal-msg" className={show(errors.tFinal) ? "hint hint--error" : "hint"}>
          {show(errors.tFinal) ?? "Simulated from 0 to this value, in model time units."}
        </p>
      </div>

      <div className="field">
        <label htmlFor="steps">Output points</label>
        <input
          id="steps"
          type="number"
          inputMode="numeric"
          step="1"
          value={steps}
          onChange={(e) => setSteps(e.target.value)}
          aria-invalid={Boolean(show(errors.steps))}
          aria-describedby="steps-msg"
          disabled={runner.busy}
        />
        <p id="steps-msg" className={show(errors.steps) ? "hint hint--error" : "hint"}>
          {show(errors.steps) ?? "How many values to record between 0 and the time span."}
        </p>
      </div>

      <fieldset className="field field--group" disabled={runner.busy}>
        <legend>Parameters</legend>
        {paramNames.length === 0 ? (
          <p className="hint">This model has no adjustable parameters.</p>
        ) : (
          paramNames.map((name) => {
            const spec = model!.parameters[name];
            const range =
              spec.min !== undefined || spec.max !== undefined ? `${spec.min ?? "−∞"} to ${spec.max ?? "∞"}` : null;
            return (
              <div key={name} className="param">
                <label htmlFor={`p-${name}`}>
                  {name}
                  {spec.unit ? <span className="unit"> ({spec.unit})</span> : null}
                </label>
                <input
                  id={`p-${name}`}
                  type="number"
                  step="any"
                  placeholder={spec.default !== undefined ? String(spec.default) : "model default"}
                  value={params[name] ?? ""}
                  onChange={(e) => setParams((p) => ({ ...p, [name]: e.target.value }))}
                  aria-invalid={Boolean(show(errors.params[name]))}
                />
                <p className={show(errors.params[name]) ? "hint hint--error" : "hint"}>
                  {show(errors.params[name]) ?? ([spec.description, range].filter(Boolean).join(". ") || "Leave blank to use the default.")}
                </p>
              </div>
            );
          })
        )}
      </fieldset>

      <button type="submit" className="btn btn-primary btn-block" disabled={runner.busy || !model}>
        {runner.busy ? "Running" : "Run simulation"}
      </button>

      <p className="phase" role="status" aria-live="polite">
        {runner.phase in PHASE_TEXT ? PHASE_TEXT[runner.phase as keyof typeof PHASE_TEXT] : ""}
      </p>

      {runner.error && (
        <p className="callout callout--bad" role="alert">
          {runner.error}
        </p>
      )}
    </form>
  );
}
