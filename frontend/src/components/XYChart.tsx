// A plain x–y chart on graph paper for the topic pages: curves, data points, shaded areas
// (the trapezoids or parabolas of an integration rule) and one marked point.
import { useEffect, useMemo, useRef, useState } from "react";
import { niceTicks, short, tickLabel } from "../chart";

export type ChartLine = { x: number[]; y: (number | null)[]; color: string; label: string };
export type ChartDots = { x: number[]; y: number[]; color: string; label: string };
export type ChartArea = { points: [number, number][]; color: string };
export type ChartMarker = { x: number; y: number; label: string };

const HEIGHT = 340;
const M = { left: 56, right: 20, top: 12, bottom: 32 };

/** Low and high ends that ignore the far tails of a curve that shoots off (like 1/x near 0). */
function yRange(core: number[], curve: number[]): [number, number] {
  let values = core;
  if (curve.length) {
    const sorted = [...curve].sort((a, b) => a - b);
    const lo = sorted[Math.floor(sorted.length * 0.02)];
    const hi = sorted[Math.ceil(sorted.length * 0.98) - 1];
    values = [...core, lo, hi];
  }
  let lo = Math.min(...values);
  let hi = Math.max(...values);
  if (!(hi > lo)) {
    lo -= 1;
    hi += 1;
  }
  const pad = (hi - lo) * 0.08;
  return [lo - pad, hi + pad];
}

export function XYChart({
  lines = [],
  dots = [],
  areas = [],
  marker = null,
  xName = "x",
  empty,
}: {
  lines?: ChartLine[];
  dots?: ChartDots[];
  areas?: ChartArea[];
  marker?: ChartMarker | null;
  xName?: string;
  empty: string;
}) {
  const wrap = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(720);
  const [hover, setHover] = useState<number | null>(null);
  const clip = `xy-clip-${useId()}`;
  useEffect(() => {
    const el = wrap.current;
    if (!el) return;
    const ro = new ResizeObserver(([entry]) => setWidth(Math.max(260, entry.contentRect.width)));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const range = useMemo(() => {
    const xs = [...lines.flatMap((l) => l.x), ...dots.flatMap((d) => d.x), ...areas.flatMap((a) => a.points.map((p) => p[0]))];
    if (!xs.length) return null;
    const core = [...dots.flatMap((d) => d.y), ...areas.flatMap((a) => a.points.map((p) => p[1]))];
    if (marker) core.push(marker.y);
    const curve = lines.flatMap((l) => l.y.filter((v): v is number => v !== null && isFinite(v)));
    const x0 = Math.min(...xs);
    const x1 = Math.max(...xs);
    return { x: [x0, x1 > x0 ? x1 : x0 + 1] as [number, number], y: yRange(core.filter(isFinite), curve) };
  }, [lines, dots, areas, marker]);

  if (!range) {
    return (
      <div ref={wrap} className="chart-empty muted">
        {empty}
      </div>
    );
  }

  const innerW = width - M.left - M.right;
  const innerH = HEIGHT - M.top - M.bottom;
  const [x0, x1] = range.x;
  const [y0, y1] = range.y;
  const sx = (x: number) => M.left + ((x - x0) / (x1 - x0)) * innerW;
  const sy = (y: number) => M.top + (1 - (y - y0) / (y1 - y0)) * innerH;
  const xt = niceTicks(x0, x1, Math.max(4, Math.round(innerW / 80)));
  const yt = niceTicks(y0, y1, 6);

  /** A path that breaks where the curve is undefined or leaves the chart far behind. */
  const path = (l: ChartLine) => {
    let d = "";
    let pen = false;
    const far = (y1 - y0) * 20;
    l.x.forEach((x, k) => {
      const y = l.y[k];
      if (y === null || !isFinite(y) || y > y1 + far || y < y0 - far) {
        pen = false;
        return;
      }
      d += `${pen ? "L" : "M"}${sx(x).toFixed(1)},${sy(y).toFixed(1)}`;
      pen = true;
    });
    return d;
  };

  const first = lines[0];
  const onMove = (e: React.MouseEvent<SVGSVGElement>) => {
    if (!first) return;
    const box = e.currentTarget.getBoundingClientRect();
    const x = x0 + ((e.clientX - box.left - M.left) / innerW) * (x1 - x0);
    if (x < x0 || x > x1) return setHover(null);
    let best = 0;
    first.x.forEach((v, k) => {
      if (Math.abs(v - x) < Math.abs(first.x[best] - x)) best = k;
    });
    setHover(best);
  };
  const hy = hover !== null && first ? first.y[hover] : null;

  return (
    <div ref={wrap} className="plot">
      <div className="plot-legend">
        {lines.map((l) => (
          <span className="legend-item" key={l.label}>
            <span className="swatch" style={{ background: l.color }} />
            {l.label}
          </span>
        ))}
        {dots.map((d) => (
          <span className="legend-item" key={d.label}>
            <span className="swatch dotted" style={{ background: d.color }} />
            {d.label}
          </span>
        ))}
        {marker && (
          <span className="legend-item">
            <span className="swatch root" />
            {marker.label}
          </span>
        )}
      </div>
      <div className="plot-area">
        <svg width={width} height={HEIGHT} role="img" aria-label={`Chart of y against ${xName}`} onMouseMove={onMove} onMouseLeave={() => setHover(null)}>
          <defs>
            <clipPath id={clip}>
              <rect x={M.left} y={M.top} width={innerW} height={innerH} />
            </clipPath>
          </defs>
          <g className="grid-major">
            {xt.ticks.map((t) => (
              <line key={`x${t}`} x1={sx(t)} x2={sx(t)} y1={M.top} y2={M.top + innerH} />
            ))}
            {yt.ticks.map((t) => (
              <line key={`y${t}`} x1={M.left} x2={M.left + innerW} y1={sy(t)} y2={sy(t)} />
            ))}
          </g>
          <rect className="frame" x={M.left} y={M.top} width={innerW} height={innerH} />
          <g className="tick-labels">
            {xt.ticks.map((t) => (
              <text key={t} x={sx(t)} y={HEIGHT - 10} textAnchor="middle">
                {tickLabel(t, xt.step)}
              </text>
            ))}
            {yt.ticks.map((t) => (
              <text key={t} x={M.left - 8} y={sy(t) + 4} textAnchor="end">
                {tickLabel(t, yt.step)}
              </text>
            ))}
            <text x={M.left + innerW} y={HEIGHT - 10} textAnchor="end" className="axis-name">
              {xName}
            </text>
          </g>
          <g clipPath={`url(#${clip})`}>
            {y0 < 0 && y1 > 0 && <line className="x-axis" x1={M.left} x2={M.left + innerW} y1={sy(0)} y2={sy(0)} />}
            {areas.map((a, k) => (
              <polygon
                key={k}
                className="area"
                style={{ color: a.color }}
                points={a.points.map(([x, y]) => `${sx(x).toFixed(1)},${sy(y).toFixed(1)}`).join(" ")}
              />
            ))}
            {lines.map((l) => (
              <path key={l.label} className="xy-line" style={{ stroke: l.color }} d={path(l)} />
            ))}
            {dots.map((d) =>
              d.x.map((x, k) => <circle key={`${d.label}${k}`} className="data-dot" style={{ fill: d.color }} cx={sx(x)} cy={sy(d.y[k])} r={4} />),
            )}
            {marker && (
              <g className="root-mark">
                <line className="drop" style={{ color: "var(--accent)" }} x1={sx(marker.x)} x2={sx(marker.x)} y1={sy(marker.y)} y2={M.top + innerH} />
                <circle cx={sx(marker.x)} cy={sy(marker.y)} r={7} />
                <circle className="root-dot" cx={sx(marker.x)} cy={sy(marker.y)} r={3} />
              </g>
            )}
            {hy !== null && hy !== undefined && first && <circle className="hover-dot" cx={sx(first.x[hover!])} cy={sy(hy)} r={3} />}
          </g>
        </svg>
      </div>
      <div className="readout mono">{hy !== null && hy !== undefined && first ? `${xName} = ${short(first.x[hover!])},  y = ${short(hy)}` : " "}</div>
    </div>
  );
}

let idCount = 0;
/** A stable id for the clip path (one chart can be on several pages). */
function useId(): string {
  const ref = useRef<string | null>(null);
  if (ref.current === null) ref.current = String(++idCount);
  return ref.current;
}
