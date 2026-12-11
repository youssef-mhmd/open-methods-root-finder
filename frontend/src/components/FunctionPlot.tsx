import { useEffect, useMemo, useRef, useState } from "react";
import { Maximize2, ZoomIn, ZoomOut } from "lucide-react";
import { api, type Plot } from "../api";
import { methodColor, niceTicks, short, tickLabel } from "../chart";

type View = { x0: number; x1: number; y0: number; y1: number };
type Curve = { x: number[]; y: (number | null)[] };

const HEIGHT = 420;
const M = { left: 56, right: 20, top: 16, bottom: 32 };

/** y-range from the samples, ignoring spikes near poles (2nd to 98th percentile), like the old plot. */
function yRange(curve: Curve, x0: number, x1: number): [number, number] {
  const ys = curve.y.filter((y, i): y is number => y !== null && curve.x[i] >= x0 && curve.x[i] <= x1).sort((a, b) => a - b);
  if (!ys.length) return [-1, 1];
  const lo = Math.min(ys[Math.floor(ys.length * 0.02)], 0);
  const hi = Math.max(ys[Math.min(ys.length - 1, Math.floor(ys.length * 0.98))], 0);
  const pad = (hi - lo) * 0.08 || 1;
  return [lo - pad, hi + pad];
}

/** The curve as SVG path segments; the line breaks where f is undefined or jumps across a pole. */
function curvePath(curve: Curve, sx: (x: number) => number, sy: (y: number) => number, view: View): string {
  const span = view.y1 - view.y0;
  const top = view.y1 + span * 4;
  const bottom = view.y0 - span * 4;
  let d = "";
  let pen = false;
  let prev: number | null = null;
  curve.x.forEach((x, i) => {
    const y = curve.y[i];
    if (y === null) {
      pen = false;
      prev = null;
      return;
    }
    const outside = y > top || y < bottom;
    // a jump from far above to far below (or back) is a pole, not a steep line
    if (prev !== null && Math.abs(y - prev) > span * 3 && Math.sign(y) !== Math.sign(prev)) pen = false;
    const yc = Math.max(bottom, Math.min(top, y));
    d += `${pen ? "L" : "M"}${sx(x).toFixed(1)},${sy(yc).toFixed(1)}`;
    pen = !outside || pen;
    prev = y;
  });
  return d;
}

export function FunctionPlot({
  plot,
  fn,
  derivative,
  emptyTitle,
}: {
  plot: Plot | null;
  fn: string;
  derivative: string | null;
  emptyTitle: string;
}) {
  const wrap = useRef<HTMLDivElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const [width, setWidth] = useState(800);
  const [view, setView] = useState<View>({ x0: -5, x1: 5, y0: -5, y1: 5 });
  const [curve, setCurve] = useState<Curve>({ x: [], y: [] });
  const [hover, setHover] = useState<{ x: number; y: number | null } | null>(null);
  const home = useRef<View | null>(null);
  const drag = useRef<{ px: number; py: number; view: View } | null>(null);

  // fit the width of the panel
  useEffect(() => {
    const el = wrap.current;
    if (!el) return;
    const ro = new ResizeObserver(([entry]) => setWidth(Math.max(260, entry.contentRect.width)));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  // a new solution: start from its own view
  useEffect(() => {
    if (!plot) {
      home.current = null;
      setCurve({ x: [], y: [] });
      setView({ x0: -5, x1: 5, y0: -5, y1: 5 });
      return;
    }
    const [x0, x1] = plot.x;
    const [y0, y1] = plot.y ?? yRange(plot.curve, x0, x1);
    const v = { x0, x1, y0, y1 };
    home.current = v;
    setCurve(plot.curve);
    setView(v);
  }, [plot]);

  // after zooming or panning, sample f(x) again over the new x-range
  useEffect(() => {
    if (!plot || !fn) return;
    const { x0, x1 } = view;
    if (curve.x.length && Math.abs(curve.x[0] - x0) < 1e-12 && Math.abs(curve.x[curve.x.length - 1] - x1) < 1e-12) return;
    const timer = setTimeout(() => {
      api.sample(fn, derivative, x0, x1).then(setCurve).catch(() => {});
    }, 120);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [view.x0, view.x1, plot]);

  const innerW = width - M.left - M.right;
  const innerH = HEIGHT - M.top - M.bottom;
  const sx = (x: number) => M.left + ((x - view.x0) / (view.x1 - view.x0)) * innerW;
  const sy = (y: number) => M.top + (1 - (y - view.y0) / (view.y1 - view.y0)) * innerH;
  const fromPx = (px: number, py: number) => ({
    x: view.x0 + ((px - M.left) / innerW) * (view.x1 - view.x0),
    y: view.y0 + (1 - (py - M.top) / innerH) * (view.y1 - view.y0),
  });

  const zoom = (factor: number, cx?: number, cy?: number) => {
    setView((v) => {
      const fx = cx ?? (v.x0 + v.x1) / 2;
      const fy = cy ?? (v.y0 + v.y1) / 2;
      return {
        x0: fx - (fx - v.x0) * factor,
        x1: fx + (v.x1 - fx) * factor,
        y0: fy - (fy - v.y0) * factor,
        y1: fy + (v.y1 - fy) * factor,
      };
    });
  };

  // the wheel zooms around the pointer (a non-passive listener, so the page does not scroll)
  useEffect(() => {
    const svg = svgRef.current;
    if (!svg) return;
    const onWheel = (e: WheelEvent) => {
      if (!plot) return;
      e.preventDefault();
      const rect = svg.getBoundingClientRect();
      const p = fromPx(e.clientX - rect.left, e.clientY - rect.top);
      zoom(e.deltaY > 0 ? 1.15 : 1 / 1.15, p.x, p.y);
    };
    svg.addEventListener("wheel", onWheel, { passive: false });
    return () => svg.removeEventListener("wheel", onWheel);
  });

  const onPointerDown = (e: React.PointerEvent) => {
    if (!plot) return;
    (e.target as Element).setPointerCapture?.(e.pointerId);
    drag.current = { px: e.clientX, py: e.clientY, view };
  };
  const onPointerMove = (e: React.PointerEvent) => {
    const rect = svgRef.current!.getBoundingClientRect();
    const d = drag.current;
    if (d) {
      const dx = ((e.clientX - d.px) / innerW) * (d.view.x1 - d.view.x0);
      const dy = ((e.clientY - d.py) / innerH) * (d.view.y1 - d.view.y0);
      setView({ x0: d.view.x0 - dx, x1: d.view.x1 - dx, y0: d.view.y0 + dy, y1: d.view.y1 + dy });
      return;
    }
    if (!plot || !curve.x.length) return;
    const { x } = fromPx(e.clientX - rect.left, e.clientY - rect.top);
    if (x < view.x0 || x > view.x1) return setHover(null);
    // nearest sample
    let best = 0;
    curve.x.forEach((cx, i) => {
      if (Math.abs(cx - x) < Math.abs(curve.x[best] - x)) best = i;
    });
    setHover({ x: curve.x[best], y: curve.y[best] });
  };
  const onPointerUp = () => {
    drag.current = null;
  };
  const reset = () => home.current && setView(home.current);

  const xt = useMemo(() => niceTicks(view.x0, view.x1, Math.max(4, Math.round(innerW / 90))), [view.x0, view.x1, innerW]);
  const yt = useMemo(() => niceTicks(view.y0, view.y1, 6), [view.y0, view.y1]);
  const minor = (t: { ticks: number[]; step: number }, lo: number, hi: number) => {
    const out: number[] = [];
    const s = t.step / 5;
    for (let v = Math.ceil(lo / s) * s; v <= hi; v += s) out.push(v);
    return out;
  };

  const roots = new Map<string, number>();
  plot?.methods.forEach((m) => {
    if (m.root !== null) roots.set(m.root.toPrecision(7), m.root);
  });

  return (
    <div className="plot">
      <div className="plot-legend">
        {plot ? (
          <>
            <span className="legend-item">
              <span className="swatch curve" />
              <span className="mono">f(x) = {plot.label}</span>
            </span>
            {plot.methods.map((m) => (
              <span className="legend-item" key={m.method}>
                <span className="swatch" style={{ background: methodColor(m.method) }} />
                {m.method}
              </span>
            ))}
            {[...roots.values()].map((r) => (
              <span className="legend-item" key={r}>
                <span className="swatch root" />
                <span className="mono">root ≈ {short(r)}</span>
              </span>
            ))}
          </>
        ) : (
          <span className="muted">{emptyTitle}</span>
        )}
        <span className="plot-tools">
          <button className="icon-btn" onClick={() => zoom(1 / 1.4)} disabled={!plot} title="Zoom in" aria-label="Zoom in">
            <ZoomIn size={16} strokeWidth={1.5} />
          </button>
          <button className="icon-btn" onClick={() => zoom(1.4)} disabled={!plot} title="Zoom out" aria-label="Zoom out">
            <ZoomOut size={16} strokeWidth={1.5} />
          </button>
          <button className="icon-btn" onClick={reset} disabled={!plot} title="Fit to the iterations (double-click)" aria-label="Reset view">
            <Maximize2 size={16} strokeWidth={1.5} />
          </button>
        </span>
      </div>

      <div ref={wrap} className="plot-area">
        <svg
          ref={svgRef}
          width={width}
          height={HEIGHT}
          className={plot ? "grab" : undefined}
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={onPointerUp}
          onPointerLeave={() => {
            setHover(null);
            drag.current = null;
          }}
          onDoubleClick={reset}
          role="img"
          aria-label={plot ? `Plot of f(x) = ${plot.label} with the iterations` : "Empty plot"}
        >
          <defs>
            <clipPath id="plot-clip">
              <rect x={M.left} y={M.top} width={innerW} height={innerH} />
            </clipPath>
          </defs>

          {/* graph paper: faint minor lines, firmer major lines */}
          <g className="grid-minor">
            {minor(xt, view.x0, view.x1).map((v) => (
              <line key={`mx${v}`} x1={sx(v)} x2={sx(v)} y1={M.top} y2={M.top + innerH} />
            ))}
            {minor(yt, view.y0, view.y1).map((v) => (
              <line key={`my${v}`} x1={M.left} x2={M.left + innerW} y1={sy(v)} y2={sy(v)} />
            ))}
          </g>
          <g className="grid-major">
            {xt.ticks.map((v) => (
              <line key={`x${v}`} x1={sx(v)} x2={sx(v)} y1={M.top} y2={M.top + innerH} />
            ))}
            {yt.ticks.map((v) => (
              <line key={`y${v}`} x1={M.left} x2={M.left + innerW} y1={sy(v)} y2={sy(v)} />
            ))}
          </g>
          <rect className="frame" x={M.left} y={M.top} width={innerW} height={innerH} />
          <g className="tick-labels">
            {xt.ticks.map((v) => (
              <text key={`tx${v}`} x={sx(v)} y={HEIGHT - 10} textAnchor="middle">
                {tickLabel(v, xt.step)}
              </text>
            ))}
            {yt.ticks.map((v) => (
              <text key={`ty${v}`} x={M.left - 8} y={sy(v) + 4} textAnchor="end">
                {tickLabel(v, yt.step)}
              </text>
            ))}
          </g>

          <g clipPath="url(#plot-clip)">
            {view.y0 < 0 && view.y1 > 0 && <line className="x-axis" x1={M.left} x2={M.left + innerW} y1={sy(0)} y2={sy(0)} />}
            {plot && <path className="curve" d={curvePath(curve, sx, sy, view)} />}

            {plot?.methods.map((m) => {
              const color = methodColor(m.method);
              return (
                <g key={m.method} style={{ color }}>
                  {m.lines.map((line, n) => {
                    const pts = line.points.filter((p): p is [number, number] => p[0] !== null && p[1] !== null);
                    if (!pts.length) return null;
                    const last = pts[pts.length - 1];
                    return (
                      <g key={n} className="step">
                        {line.drop !== null && (
                          <line className="drop" x1={sx(last[0])} x2={sx(last[0])} y1={sy(0)} y2={sy(line.drop)} />
                        )}
                        {pts.length > 1 ? (
                          <>
                            <polyline className="step-line" points={pts.map(([x, y]) => `${sx(x)},${sy(y)}`).join(" ")} />
                            {pts.slice(0, -1).map(([x, y], k) => (
                              <circle key={k} className="iterate" cx={sx(x)} cy={sy(y)} r={3.5} />
                            ))}
                          </>
                        ) : (
                          <path className="midpoint" d={`M${sx(last[0]) - 4},${sy(0) - 4}l8,8m0,-8l-8,8`} />
                        )}
                        <line className="lands" x1={sx(last[0])} x2={sx(last[0])} y1={sy(0) - 4} y2={sy(0) + 4} />
                      </g>
                    );
                  })}
                </g>
              );
            })}

            {[...roots.values()].map((r) => (
              <g key={r} className="root-mark">
                <circle cx={sx(r)} cy={sy(0)} r={7} />
                <circle cx={sx(r)} cy={sy(0)} r={2.5} className="root-dot" />
              </g>
            ))}

            {hover && hover.y !== null && <circle className="hover-dot" cx={sx(hover.x)} cy={sy(hover.y)} r={4} />}
          </g>
        </svg>
        {plot && (
          <div className="readout mono">
            {hover ? (
              <>
                x = {short(hover.x)} · f(x) = {short(hover.y)}
              </>
            ) : (
              <span className="muted">Scroll to zoom · drag to move · double-click to fit</span>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
