import { useCallback, useState } from "react";
import Nav from "./components/Nav";
import Story from "./components/Story";
import SetupForm from "./components/SetupForm";
import ResultPanel from "./components/ResultPanel";
import RunsList from "./components/RunsList";
import Footer from "./components/Footer";
import { useHealth, useModels, useRunner, useRuns } from "./hooks/useApi";
import type { RunRecord } from "./lib/types";

function scrollToResults() {
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  requestAnimationFrame(() =>
    document.getElementById("results")?.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "nearest" }),
  );
}

export default function App() {
  const health = useHealth();
  const modelsState = useModels(health);
  const { runs, add, patch, clear } = useRuns();
  const [activeId, setActiveId] = useState<string | null>(null);

  const onDone = useCallback(
    (record: RunRecord) => {
      add(record);
      setActiveId(record.runId);
      scrollToResults();
    },
    [add],
  );
  const runner = useRunner(onDone);

  const active = runs.find((r) => r.runId === activeId) ?? runs[0] ?? null;
  const firstModel = modelsState.status === "ready" ? (modelsState.models[0] ?? null) : null;

  function openRun(runId: string) {
    setActiveId(runId);
    document.getElementById("simulate")?.scrollIntoView({
      behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth",
    });
  }

  return (
    <>
      <a href="#simulate" className="skip-link">
        Skip to the simulator
      </a>
      <Nav health={health} />
      <main>
        <Story model={firstModel} health={health} />

        <section id="simulate" className="bench-section" aria-labelledby="simulate-title">
          <div className="bench-inner">
            <h2 id="simulate-title" className="section-title">
              Run a simulation
            </h2>
            <p className="section-copy">
              Choose a model and a time span. The result, an explanation of it, and a replay check all appear alongside.
            </p>
            <div className="bench">
              <SetupForm modelsState={modelsState} health={health} runner={runner} />
              <ResultPanel record={active} runner={runner} onPatch={patch} />
            </div>
          </div>
        </section>

        <RunsList runs={runs} activeId={active?.runId ?? null} onOpen={openRun} onClear={clear} />
      </main>
      <Footer />
    </>
  );
}
