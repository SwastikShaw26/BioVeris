import { lazy, Suspense } from "react";
import Chart from "./Chart";
import ExplanationPanel from "./ExplanationPanel";
import ReplayPanel from "./ReplayPanel";
import { fmtDate, fmtNum, shortId } from "../lib/format";
import type { RunPhase, Runner } from "../hooks/useApi";
import type { RunRecord } from "../lib/types";

const LazyResultScene = lazy(() => import("../scene/ResultScene"));

const PHASE_LABEL: Record<RunPhase, string> = {
  idle: "",
  failed: "",
  submitting: "Sending the run to the API",
  queued: "Queued, waiting for the worker",
  running: "Running the simulation",
};

function summarise(time: number[], values: number[]) {
  let peak = values[0] ?? 0;
  let at = time[0] ?? 0;
  values.forEach((v, i) => {
    if (v > peak) {
      peak = v;
      at = time[i];
    }
  });
  return { start: values[0], end: values[values.length - 1], peak, at };
}

interface Props {
  record: RunRecord | null;
  runner: Runner;
  onPatch: (runId: string, change: Partial<RunRecord>) => void;
}

export default function ResultPanel({ record, runner, onPatch }: Props) {
  if (!record && !runner.busy) {
    return (
      <div className="results results--empty" id="results">
        <h3 className="panel-title">Result</h3>
        <p className="empty-title">No result yet</p>
        <p className="empty-copy">Set a time span and press Run simulation. The chart, a summary, and the checks appear here.</p>
      </div>
    );
  }

  if (!record) {
    return (
      <div className="results" id="results" aria-busy="true">
        <h3 className="panel-title">Result</h3>
        <div className="skeleton" aria-hidden="true">
          <span />
        </div>
        <p className="phase" role="status">
          {PHASE_LABEL[runner.phase]}
        </p>
      </div>
    );
  }

  const names = Object.keys(record.result.species);
  const stale = runner.busy; // keep the previous frame while a new run loads

  return (
    <div className={`results ${stale ? "results--stale" : ""}`} id="results" aria-busy={stale}>
      <div className="results-head">
        <div>
          <h3 className="panel-title">{record.modelName}</h3>
          <p className="results-meta">
            Run <span className="mono">{shortId(record.runId)}</span>, {fmtDate(record.createdAt)}
          </p>
        </div>
        {stale && (
          <p className="phase" role="status">
            {PHASE_LABEL[runner.phase]}
          </p>
        )}
      </div>

      <Chart key={record.runId} time={record.result.time} species={record.result.species} />

      <Suspense fallback={<p className="result-scene__loading" role="status">Preparing 3D result view…</p>}>
        <LazyResultScene key={record.runId} result={record.result} />
      </Suspense>

      <table className="summary">
        <caption>Calculated from the returned values</caption>
        <thead>
          <tr>
            <th scope="col">Species</th>
            <th scope="col">Start</th>
            <th scope="col">End</th>
            <th scope="col">Peak</th>
            <th scope="col">Peak at time</th>
          </tr>
        </thead>
        <tbody>
          {names.map((n) => {
            const s = summarise(record.result.time, record.result.species[n]);
            return (
              <tr key={n}>
                <th scope="row">{n}</th>
                <td>{fmtNum(s.start)}</td>
                <td>{fmtNum(s.end)}</td>
                <td>{fmtNum(s.peak)}</td>
                <td>{fmtNum(s.at)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>

      <details className="record">
        <summary>Run record</summary>
        <dl>
          <dt>Run ID</dt>
          <dd className="mono">{record.runId}</dd>
          <dt>Time span</dt>
          <dd>
            0 to {fmtNum(record.tFinal)}, {record.steps} output points
          </dd>
          {Object.keys(record.overrides).length > 0 && (
            <>
              <dt>Parameters</dt>
              <dd className="mono">
                {Object.entries(record.overrides)
                  .map(([k, v]) => `${k} = ${v}`)
                  .join(", ")}
              </dd>
            </>
          )}
          {record.hashes.model_file_sha256 && (
            <>
              <dt>Model file SHA-256</dt>
              <dd className="mono">{record.hashes.model_file_sha256}</dd>
            </>
          )}
          {record.hashes.parameter_config_sha256 && (
            <>
              <dt>Parameters SHA-256</dt>
              <dd className="mono">{record.hashes.parameter_config_sha256}</dd>
            </>
          )}
          {record.hashes.simulation_config_sha256 && (
            <>
              <dt>Configuration SHA-256</dt>
              <dd className="mono">{record.hashes.simulation_config_sha256}</dd>
            </>
          )}
        </dl>
      </details>

      <ExplanationPanel key={`e-${record.runId}`} record={record} onPatch={onPatch} />
      <ReplayPanel key={`r-${record.runId}`} record={record} onPatch={onPatch} />
    </div>
  );
}
