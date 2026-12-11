import { useEffect, useRef, useState } from "react";
import { methodColor, niceTicks } from "../chart";

const HEIGHT = 260;
const M = { left: 64, right: 20, top: 12, bottom: 32 };

/** Error (%) against iteration on a log scale, one line per method. */
type Series = { method: string; errors: { iteration: number[]; error: number[] } };

export function ConvergenceChart({
  results,
  emptyText = "No errors to draw yet. Solve with Both (compare) or Compare all to see how fast each method closes in.",
}: {
  results: Series[];
  emptyText?: string;
}) {
  const wrap = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(720);
  useEffect(() => {
    const el = wrap.current;
    if (!el) return;
    const ro = new ResizeObserver(([entry]) => setWidth(Math.max(260, entry.contentRect.width)));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const series = results.filter((r) => r.errors.iteration.length > 0);
  if (!series.length) {
    return (
      <div ref={wrap} className="chart-empty muted">
        {emptyText}
      </div>
    );
  }
  const maxIter = Math.max(...series.flatMap((r) => r.errors.iteration));
  const logs = series.flatMap((r) => r.errors.error.map((e) => Math.log10(e)));
  let lo = Math.floor(Math.min(...logs));
  let hi = Math.ceil(Math.max(...logs));
  if (hi === lo) hi = lo + 1;
  const innerW = width - M.left - M.right;
  const innerH = HEIGHT - M.top - M.bottom;
  const sx = (i: number) => M.left + ((i - 1) / Math.max(1, maxIter - 1)) * innerW;
  const sy = (log: number) => M.top + (1 - (log - lo) / (hi - lo)) * innerH;
  const decadeStep = Math.max(1, Math.ceil((hi - lo) / 6));
  const decades: number[] = [];
  for (let d = lo; d <= hi; d += decadeStep) decades.push(d);
  const xt = niceTicks(1, maxIter, Math.min(maxIter, Math.max(4, Math.round(innerW / 70))));
  const xTicks = xt.ticks.filter((t) => Number.isInteger(t) && t >= 1);

  return (
    <div ref={wrap}>
      <div className="plot-legend">
        {series.map((r) => (
          <span className="legend-item" key={r.method}>
            <span className="swatch" style={{ background: methodColor(r.method) }} />
            {r.method}
          </span>
        ))}
      </div>
      <svg width={width} height={HEIGHT} role="img" aria-label="Error against iteration on a log scale">
        <g className="grid-major">
          {decades.map((d) => (
            <line key={d} x1={M.left} x2={M.left + innerW} y1={sy(d)} y2={sy(d)} />
          ))}
          {xTicks.map((t) => (
            <line key={`x${t}`} x1={sx(t)} x2={sx(t)} y1={M.top} y2={M.top + innerH} />
          ))}
        </g>
        <rect className="frame" x={M.left} y={M.top} width={innerW} height={innerH} />
        <g className="tick-labels">
          {decades.map((d) => (
            <text key={d} x={M.left - 8} y={sy(d) + 4} textAnchor="end">
              {`1e${d}`.replace("-", "−")}
            </text>
          ))}
          {xTicks.map((t) => (
            <text key={t} x={sx(t)} y={HEIGHT - 10} textAnchor="middle">
              {t}
            </text>
          ))}
          <text x={M.left + innerW} y={HEIGHT - 10} textAnchor="end" className="axis-name">
            iteration
          </text>
        </g>
        {series.map((r) => (
          <g key={r.method} style={{ color: methodColor(r.method) }}>
            <polyline
              className="step-line"
              points={r.errors.iteration.map((it, k) => `${sx(it)},${sy(Math.log10(r.errors.error[k]))}`).join(" ")}
            />
            {r.errors.iteration.map((it, k) => (
              <circle key={k} className="iterate" cx={sx(it)} cy={sy(Math.log10(r.errors.error[k]))} r={3} />
            ))}
          </g>
        ))}
      </svg>
    </div>
  );
}
