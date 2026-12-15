import { useState } from "react";
import { fmtDate, fmtNum, shortId } from "../lib/format";
import type { RunRecord } from "../lib/types";

interface Props {
  runs: RunRecord[];
  activeId: string | null;
  onOpen: (runId: string) => void;
  onClear: () => void;
}

export default function RunsList({ runs, activeId, onOpen, onClear }: Props) {
  const [confirming, setConfirming] = useState(false);

  return (
    <section id="runs" className="runs" aria-labelledby="runs-title">
      <div className="runs-inner">
        <div className="runs-head">
          <div>
            <h2 id="runs-title" className="section-title section-title--sm">
              Run history
            </h2>
            <p className="section-copy">Finished runs are kept in this browser, so you can reopen a chart after a restart.</p>
          </div>
          {runs.length > 0 &&
            (confirming ? (
              <div className="confirm" role="group" aria-label="Confirm clearing history">
                <span>Remove all {runs.length} runs from this browser?</span>
                <button
                  type="button"
                  className="btn btn-danger btn-sm"
                  onClick={() => {
                    onClear();
                    setConfirming(false);
                  }}
                >
                  Clear history
                </button>
                <button type="button" className="btn btn-quiet btn-sm" onClick={() => setConfirming(false)}>
                  Keep
                </button>
              </div>
            ) : (
              <button type="button" className="btn btn-quiet btn-sm" onClick={() => setConfirming(true)}>
                Clear history
              </button>
            ))}
        </div>

        {runs.length === 0 ? (
          <p className="empty-copy">No runs yet. Run a simulation above and it will be listed here.</p>
        ) : (
          <div className="table-wrap">
            <table className="runs-table">
              <thead>
                <tr>
                  <th scope="col">Started</th>
                  <th scope="col">Model</th>
                  <th scope="col">Time span</th>
                  <th scope="col">Points</th>
                  <th scope="col">Run ID</th>
                  <th scope="col">
                    <span className="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {runs.map((r) => (
                  <tr key={r.runId} className={r.runId === activeId ? "is-active" : ""}>
                    <td>{fmtDate(r.createdAt)}</td>
                    <td>{r.modelName}</td>
                    <td>0 to {fmtNum(r.tFinal)}</td>
                    <td>{r.steps}</td>
                    <td className="mono">{shortId(r.runId)}</td>
                    <td className="cell-action">
                      <button
                        type="button"
                        className="btn btn-quiet btn-sm"
                        onClick={() => onOpen(r.runId)}
                        aria-label={`Open run ${shortId(r.runId)}`}
                        aria-current={r.runId === activeId ? "true" : undefined}
                      >
                        {r.runId === activeId ? "Showing" : "Open"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
