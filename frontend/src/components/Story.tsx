import { useEffect, useRef, useState, type CSSProperties } from "react";
import SceneCanvas from "../scene/SceneCanvas";
import { story } from "../lib/story";
import { clamp, humanise } from "../lib/format";
import type { ModelInfo } from "../lib/types";
import type { Health } from "../hooks/useApi";

/** Where each text layer fades in (a to b) and out (c to d), as scroll progress. */
const win = (a: number, b: number, c: number, d: number) =>
  ({ "--a": a, "--b": b, "--c": c, "--d": d }) as CSSProperties;

interface Props {
  model: ModelInfo | null;
  health: Health;
}

export default function Story({ model, health }: Props) {
  const rootRef = useRef<HTMLElement>(null);
  const [glOk, setGlOk] = useState(true);

  // The centre vial's label shows the real model from the API.
  useEffect(() => {
    story.label = model
      ? { name: model.name, id: model.model_id, version: model.version }
      : { name: "", id: "", version: "" };
  }, [model]);

  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    const syncMotion = () => {
      story.reducedMotion = mq.matches;
    };
    syncMotion();
    mq.addEventListener("change", syncMotion);

    const onMove = (e: PointerEvent) => {
      story.pointerX = (e.clientX / window.innerWidth) * 2 - 1;
      story.pointerY = (e.clientY / window.innerHeight) * 2 - 1;
    };
    window.addEventListener("pointermove", onMove, { passive: true });

    let raf = 0;
    let smoothed = 0;
    const tick = () => {
      const el = rootRef.current;
      if (el) {
        const rect = el.getBoundingClientRect();
        const total = Math.max(1, rect.height - window.innerHeight);
        const target = clamp(-rect.top / total, 0, 1);
        smoothed += (target - smoothed) * (story.reducedMotion ? 1 : 0.1);
        if (Math.abs(target - smoothed) < 0.0004) smoothed = target;
        story.progress = smoothed;
        el.style.setProperty("--p", smoothed.toFixed(4));
        const cta = smoothed > 0.9 ? "on" : "off";
        if (el.dataset.cta !== cta) el.dataset.cta = cta;
      }
      raf = requestAnimationFrame(tick);
    };
    tick();

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("pointermove", onMove);
      mq.removeEventListener("change", syncMotion);
    };
  }, []);

  const apiNote =
    health === "offline"
      ? "The API is not running yet. Start the backend to load the model registry."
      : "Loading the model registry.";

  return (
    <section
      id="overview"
      ref={rootRef}
      className="story"
      style={{ "--p": 0 } as CSSProperties}
      aria-label="Overview"
    >
      <div className={`story-stage ${glOk ? "" : "story-stage--flat"}`}>
        <SceneCanvas onUnavailable={() => setGlOk(false)} />

        {/* 1. headline over the row of vials */}
        <div className="layer layer-hero" style={win(-0.1, 0, 0.1, 0.19)}>
          <h1 className="hero-title">
            Biology simulated.
            <br />
            Science <span className="grad">verified.</span>
          </h1>
          <p className="hero-sub">
            Run published SBML models, replay every result, and read explanations that cite their sources.
          </p>
        </div>

        <p className="layer layer-hint" style={win(-0.1, 0, 0.03, 0.08)}>
          Scroll to open the model
        </p>

        {/* 2. the model on the centre vial */}
        <div className="layer layer-caption" style={win(0.09, 0.15, 0.2, 0.27)}>
          {model ? (
            <>
              <p className="caption-name">{model.name}</p>
              <p className="caption-id">{model.model_id}</p>
              <p className="caption-copy">{model.description}</p>
            </>
          ) : (
            <p className="caption-copy">{apiNote}</p>
          )}
        </div>

        {/* 3. what happens inside: recorded, replayable runs */}
        <div className="layer layer-left" style={win(0.6, 0.7, 2, 3)}>
          <h2 className="stage-title">
            Every run is recorded.
            <br />
            Every run can be replayed.
          </h2>
          <p className="stage-copy">
            Each simulation stores a hash of its model file, parameters and settings. Replay a run later to check that
            the outputs still match.
          </p>
          <p className="stage-tag">reproducibility // sha-256</p>
        </div>

        <dl className="layer layer-right" style={win(0.68, 0.78, 2, 3)}>
          <div>
            <dt>Licence</dt>
            <dd>{model ? humanise(model.licence) : "–"}</dd>
          </div>
          <div>
            <dt>Model version</dt>
            <dd>{model ? `v${model.version}` : "–"}</dd>
          </div>
        </dl>

        <div className="layer layer-cta" style={win(0.84, 0.92, 2, 3)}>
          <a href="#simulate" className="btn btn-primary">
            Run a simulation
          </a>
        </div>

        <div className="story-line" aria-hidden="true">
          <span />
        </div>
      </div>
    </section>
  );
}
