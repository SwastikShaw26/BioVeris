import { useState } from "react";
import * as api from "../lib/api";
import RichText from "./RichText";
import type { RunRecord } from "../lib/types";

const FALLBACK_DISCLAIMER =
  "This explanation is for research purposes only and does not imply clinical validation or patient-specific prediction.";

interface Props {
  record: RunRecord;
  onPatch: (runId: string, change: Partial<RunRecord>) => void;
}

export default function ExplanationPanel({ record, onPatch }: Props) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const ex = record.explanation;

  async function request() {
    setLoading(true);
    setError(null);
    try {
      const explanation = await api.explainRun(record.runId);
      onPatch(record.runId, { explanation });
    } catch (err) {
      setError(api.describeError(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="block" aria-labelledby="explain-title">
      <div className="block-head">
        <div>
          <h4 id="explain-title" className="block-title">
            Explanation
          </h4>
          <p className="block-sub">A plain-language reading of this run, with the sources it relies on.</p>
        </div>
        <button type="button" className="btn btn-quiet" onClick={request} disabled={loading}>
          {loading ? "Writing" : ex ? "Explain again" : "Explain this result"}
        </button>
      </div>

      {error && (
        <p className="callout callout--bad" role="alert">
          {error}
        </p>
      )}

      {ex && (
        <div className="explain">
          {ex.explanation
            .split(/\n{2,}|\n/)
            .map((p) => p.trim())
            .filter(Boolean)
            .map((p, i) => (
              <p key={i}>
                <RichText text={p} />
              </p>
            ))}

          <p className="tag-row">
            <span className="tag">{ex.template ? "Template explanation" : "Written by a language model"}</span>
          </p>

          {ex.citations.length > 0 && (
            <>
              <h5 className="mini-title">Sources</h5>
              <ul className="citations">
                {ex.citations.map((c, i) => (
                  <li key={i}>
                    <span className="cite-title">{c.title}</span>
                    <span className="cite-meta">
                      {[c.authors, c.year].filter(Boolean).join(", ")}
                      {c.doi ? (
                        <>
                          {" "}
                          <a href={`https://doi.org/${encodeURI(c.doi)}`} target="_blank" rel="noreferrer noopener">
                            doi:{c.doi}
                          </a>
                        </>
                      ) : null}
                    </span>
                  </li>
                ))}
              </ul>
            </>
          )}

          <p className="disclaimer">{ex.research_use_disclaimer || FALLBACK_DISCLAIMER}</p>
        </div>
      )}
    </section>
  );
}
