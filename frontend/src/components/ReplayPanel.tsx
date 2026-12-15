import { useState } from "react";
import * as api from "../lib/api";
import { interpretReplay } from "../lib/replay";
import { fmtNum } from "../lib/format";
import type { RunRecord } from "../lib/types";

interface Props {
  record: RunRecord;
  onPatch: (runId: string, change: Partial<RunRecord>) => void;
}

export default function ReplayPanel({ record, onPatch }: Props) {
  const [tolerance, setTolerance] = useState("1e-8");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const report = record.replay;
  const verdict = report ? interpretReplay(report) : null;

  const tol = Number(tolerance);
  const tolOk = tolerance.trim() !== "" && Number.isFinite(tol) && tol > 0;

  async function check() {
    if (!tolOk) return;
    setLoading(true);
    setError(null);
    try {
      const replay = await api.replayRun(record.runId, tol);
      onPatch(record.runId, { replay });
    } catch (err) {
      setError(api.describeError(err));
    } finally {
      setLoading(false);
    }
  }

  const details = Object.entries(report?.species_details ?? {});

  return (
    <section className="block" aria-labelledby="replay-title">
      <div className="block-head">
        <div>
          <h4 id="replay-title" className="block-title">
            Replay check
          </h4>
          <p className="block-sub">Runs the stored configuration again and compares the outputs with this result.</p>
        </div>
      </div>

      <div className="replay-controls">
        <div className="field field--inline">
          <label htmlFor="tolerance">Tolerance</label>
          <input
            id="tolerance"
            type="text"
            inputMode="decimal"
            className="mono"
            value={tolerance}
            onChange={(e) => setTolerance(e.target.value)}
            aria-invalid={!tolOk}
            aria-describedby="tolerance-msg"
          />
        </div>
        <button type="button" className="btn btn-quiet" onClick={check} disabled={loading || !tolOk}>
          {loading ? "Checking" : report ? "Check again" : "Check by replay"}
        </button>
      </div>
      <p id="tolerance-msg" className={tolOk ? "hint" : "hint hint--error"}>
        {tolOk ? "Largest allowed difference between the original and replayed values." : "Enter a number greater than 0, such as 1e-8."}
      </p>

      {error && (
        <p className="callout callout--bad" role="alert">
          {error}
        </p>
      )}

      {report && verdict && (
        <div className="replay-result">
          <p className="verdict-row">
            <span className={`chip chip--${verdict.tone}`}>{verdict.label}</span>
            {verdict.note && <span className="verdict-note">{verdict.note}</span>}
          </p>

          {details.length > 0 && (
            <table className="mini-table">
              <thead>
                <tr>
                  <th scope="col">Species</th>
                  <th scope="col">Largest difference</th>
                  <th scope="col">Within tolerance</th>
                </tr>
              </thead>
              <tbody>
                {details.map(([name, d]) => (
                  <tr key={name}>
                    <th scope="row">{name}</th>
                    <td className="mono">
                      {d.max_absolute_difference !== undefined
                        ? fmtNum(d.max_absolute_difference)
                        : d.original_length !== undefined
                          ? `lengths ${d.original_length} and ${d.replay_length}`
                          : "–"}
                    </td>
                    <td>{(d.within_tolerance ?? d.match) ? "Yes" : "No"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {(report.original_hash || report.replay_hash) && (
            <details className="record">
              <summary>Output hashes</summary>
              <dl>
                {report.original_hash && (
                  <>
                    <dt>Original</dt>
                    <dd className="mono">{report.original_hash}</dd>
                  </>
                )}
                {report.replay_hash && (
                  <>
                    <dt>Replay</dt>
                    <dd className="mono">{report.replay_hash}</dd>
                  </>
                )}
                {report.tolerance !== undefined && (
                  <>
                    <dt>Tolerance used</dt>
                    <dd className="mono">{String(report.tolerance)}</dd>
                  </>
                )}
              </dl>
            </details>
          )}
        </div>
      )}
    </section>
  );
}
