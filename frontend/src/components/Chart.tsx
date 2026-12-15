import { useEffect, useMemo, useRef, useState } from "react";
import { fmtNum, niceCeil, niceTicks } from "../lib/format";

// Validated for colour-vision separation and contrast on the chart surface
// (scripts/validate_palette.js, light mode, surface #f7f8f3). Order is fixed:
// a species keeps its colour whichever others are hidden.
const SERIES_COLORS = ["#1f78a8", "#c9791a", "#2f8f5b", "#a8477a"];
const MAX_SERIES = SERIES_COLORS.length;

interface Props {
  time: number[];
  species: Record<string, number[]>;
}

function useWidth<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [width, setWidth] = useState(640);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const ro = new ResizeObserver(() => setWidth(el.clientWidth || 640));
    ro.observe(el);
    setWidth(el.clientWidth || 640);
    return () => ro.disconnect();
  }, []);
  return [ref, width] as const;
}

function sameSeries(a: number[], b: number[]) {
  if (a.length !== b.length) return false;
  let scale = 1e-12;
  for (const v of a) scale = Math.max(scale, Math.abs(v));
  return a.every((v, i) => Math.abs(v - b[i]) <= scale * 1e-9);
}

export default function Chart({ time, species }: Props) {
  const [wrapRef, width] = useWidth<HTMLDivElement>();
  const [hover, setHover] = useState<number | null>(null);
  const [hidden, setHidden] = useState<Set<string>>(new Set());
  const [tableOpen, setTableOpen] = useState(false);

  const allNames = Object.keys(species);
  const names = allNames.slice(0, MAX_SERIES);
  const colorOf = (name: string) => SERIES_COLORS[names.indexOf(name)];
  const shown = names.filter((n) => !hidden.has(n));

  const height = width < 520 ? 260 : 340;
  const m = { t: 16, r: shown.length > 1 ? 56 : 20, b: 38, l: 52 };
  const iw = Math.max(40, width - m.l - m.r);
  const ih = height - m.t - m.b;

  const { x0, x1, yMax, yMin } = useMemo(() => {
    let hi = 0;
    let lo = 0;
    for (const n of shown) {
      for (const v of species[n]) {
        if (v > hi) hi = v;
        if (v < lo) lo = v;
      }
    }
    return {
      x0: time[0] ?? 0,
      x1: time[time.length - 1] ?? 1,
      yMax: hi > 0 ? niceCeil(hi * 1.04) : 1,
      yMin: lo < 0 ? -niceCeil(-lo * 1.04) : 0,
    };
  }, [time, species, shown.join("|")]); // eslint-disable-line react-hooks/exhaustive-deps

  const sx = (t: number) => m.l + ((t - x0) / (x1 - x0 || 1)) * iw;
  const sy = (v: number) => m.t + (1 - (v - yMin) / (yMax - yMin || 1)) * ih;

  const paths = useMemo(
    () =>
      Object.fromEntries(
        names.map((n) => [n, species[n].map((v, i) => `${i ? "L" : "M"}${sx(time[i]).toFixed(1)},${sy(v).toFixed(1)}`).join("")]),
      ),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [time, species, width, yMax, yMin],
  );

  const yTicks = niceTicks(yMin, yMax, 5);
  const xTicks = niceTicks(x0, x1, width < 520 ? 4 : 6);

  function indexAt(clientX: number, svg: SVGSVGElement) {
    const rect = svg.getBoundingClientRect();
    const t = x0 + ((clientX - rect.left - m.l) / iw) * (x1 - x0);
    let lo = 0;
    let hi = time.length - 1;
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (time[mid] < t) lo = mid;
      else hi = mid;
    }
    return Math.abs(time[lo] - t) <= Math.abs(time[hi] - t) ? lo : hi;
  }

  function onKey(e: React.KeyboardEvent) {
    if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
    e.preventDefault();
    const step = e.key === "ArrowRight" ? 1 : -1;
    setHover((h) => Math.min(time.length - 1, Math.max(0, (h ?? (step > 0 ? -1 : time.length)) + step)));
  }

  function toggle(name: string) {
    setHidden((prev) => {
      const next = new Set(prev);
      if (next.has(name)) next.delete(name);
      else if (shown.length > 1) next.add(name); // never hide the last series
      return next;
    });
  }

  // Direct end labels, only when the line ends are far enough apart to read.
  const ends = shown.map((n) => ({ n, y: sy(species[n][species[n].length - 1]) })).sort((a, b) => a.y - b.y);
  const endLabelsFit = ends.every((e, i) => i === 0 || e.y - ends[i - 1].y >= 16);

  const identical: [string, string][] = [];
  for (let i = 0; i < shown.length; i++) {
    for (let j = i + 1; j < shown.length; j++) {
      if (sameSeries(species[shown[i]], species[shown[j]])) identical.push([shown[i], shown[j]]);
    }
  }

  const tipLeft = hover !== null ? sx(time[hover]) : 0;
  const flip = tipLeft > width * 0.62;

  return (
    <figure className="chart" ref={wrapRef}>
      <div className="chart-legend" role="group" aria-label="Species">
        {names.map((n) => (
          <button
            key={n}
            type="button"
            className={hidden.has(n) ? "is-off" : ""}
            aria-pressed={!hidden.has(n)}
            onClick={() => toggle(n)}
          >
            <i style={{ background: colorOf(n) }} aria-hidden="true" />
            {n}
          </button>
        ))}
      </div>

      <div className="chart-plot">
        <svg
          width={width}
          height={height}
          tabIndex={0}
          role="img"
          aria-label={`Line chart of ${names.join(", ")} against time, ${time.length} points from ${fmtNum(x0)} to ${fmtNum(x1)}. Use the arrow keys to read values.`}
          onPointerMove={(e) => setHover(indexAt(e.clientX, e.currentTarget))}
          onPointerLeave={() => setHover(null)}
          onKeyDown={onKey}
          onBlur={() => setHover(null)}
        >
          {yTicks.map((t) => (
            <g key={`y${t}`}>
              <line x1={m.l} x2={m.l + iw} y1={sy(t)} y2={sy(t)} className={t === 0 ? "axis" : "grid"} />
              <text x={m.l - 10} y={sy(t)} dy="0.32em" textAnchor="end" className="tick">
                {fmtNum(t)}
              </text>
            </g>
          ))}
          {xTicks.map((t) => (
            <text key={`x${t}`} x={sx(t)} y={height - 14} textAnchor="middle" className="tick">
              {fmtNum(t)}
            </text>
          ))}
          <text x={m.l + iw} y={height - 1} textAnchor="end" className="tick tick--title">
            time
          </text>

          {shown.map((n) => (
            <path
              key={`${n}-${time.length}-${time[time.length - 1]}`}
              d={paths[n]}
              pathLength={1}
              fill="none"
              stroke={colorOf(n)}
              strokeWidth={2}
              strokeLinejoin="round"
              strokeLinecap="round"
              className="line-draw"
            />
          ))}

          {shown.map((n) => {
            const last = species[n].length - 1;
            return (
              <g key={`end-${n}`}>
                <circle cx={sx(time[last])} cy={sy(species[n][last])} r={4} fill={colorOf(n)} className="dot-ring" />
                {endLabelsFit && shown.length > 1 && (
                  <text x={sx(time[last]) + 10} y={sy(species[n][last])} dy="0.32em" className="end-label">
                    {n}
                  </text>
                )}
              </g>
            );
          })}

          {hover !== null && (
            <g pointerEvents="none">
              <line x1={sx(time[hover])} x2={sx(time[hover])} y1={m.t} y2={m.t + ih} className="cross" />
              {shown.map((n) => (
                <circle
                  key={`h-${n}`}
                  cx={sx(time[hover])}
                  cy={sy(species[n][hover])}
                  r={4.5}
                  fill={colorOf(n)}
                  className="dot-ring"
                />
              ))}
            </g>
          )}
        </svg>

        {hover !== null && (
          <div
            className="chart-tip"
            style={{ left: flip ? undefined : tipLeft + 14, right: flip ? width - tipLeft + 14 : undefined, top: m.t + 6 }}
            role="status"
          >
            <p className="tip-time">time {fmtNum(time[hover])}</p>
            {shown.map((n) => (
              <p key={n} className="tip-row">
                <i style={{ background: colorOf(n) }} aria-hidden="true" />
                <b>{fmtNum(species[n][hover])}</b>
                <span>{n}</span>
              </p>
            ))}
          </div>
        )}
      </div>

      {allNames.length > MAX_SERIES && (
        <p className="chart-note">
          Showing the first {MAX_SERIES} of {allNames.length} species. The data table lists all of them.
        </p>
      )}
      {identical.map(([a, b]) => (
        <p key={`${a}-${b}`} className="chart-note">
          {a} and {b} have identical values in this run, so their lines overlap.
        </p>
      ))}

      <details className="chart-table" onToggle={(e) => setTableOpen((e.currentTarget as HTMLDetailsElement).open)}>
        <summary>View data table</summary>
        {tableOpen && (
          <div className="chart-table-scroll" tabIndex={0}>
            <table>
              <thead>
                <tr>
                  <th scope="col">time</th>
                  {allNames.map((n) => (
                    <th key={n} scope="col">
                      {n}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {time.map((t, i) => (
                  <tr key={i}>
                    <td>{fmtNum(t)}</td>
                    {allNames.map((n) => (
                      <td key={n}>{fmtNum(species[n][i])}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </details>
    </figure>
  );
}
