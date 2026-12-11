// Small helpers shared by the two charts: tick positions, tick labels and method colours.

/** About `count` round tick values between lo and hi (1, 2 or 5 times a power of ten apart). */
export function niceTicks(lo: number, hi: number, count = 6): { ticks: number[]; step: number } {
  const span = hi - lo;
  if (!(span > 0) || !isFinite(span)) return { ticks: [lo], step: 1 };
  const raw = span / count;
  const mag = Math.pow(10, Math.floor(Math.log10(raw)));
  const norm = raw / mag;
  const step = (norm < 1.5 ? 1 : norm < 3.5 ? 2 : norm < 7.5 ? 5 : 10) * mag;
  const ticks: number[] = [];
  for (let t = Math.ceil(lo / step) * step; t <= hi + step * 1e-9; t += step) {
    ticks.push(Math.abs(t) < step * 1e-9 ? 0 : t);
  }
  return { ticks, step };
}

/** A tick label with just enough decimals for the step: 0.25, 1.5, 2, 1e+6. */
export function tickLabel(v: number, step: number): string {
  if (v === 0) return "0";
  const a = Math.abs(v);
  if (a >= 1e6 || a < 1e-4) return v.toExponential(1).replace("e+", "e");
  const decimals = Math.max(0, Math.min(8, -Math.floor(Math.log10(step) + 1e-9)));
  return v.toFixed(decimals).replace("-", "−");
}

/** A number for the readout: about 6 significant figures. */
export function short(v: number | null | undefined): string {
  if (v === null || v === undefined || !isFinite(v)) return "—";
  const a = Math.abs(v);
  if (a !== 0 && (a >= 1e7 || a < 1e-5)) return v.toExponential(4).replace("-", "−");
  return Number(v.toPrecision(6)).toString().replace("-", "−");
}

// Each method has its own colour in both charts and the tables (see --m-* in styles.css).
export const METHOD_KEY: Record<string, string> = {
  "Newton-Raphson": "newton",
  Secant: "secant",
  "Modified Secant": "modsecant",
  Bisection: "bisection",
  "Newton's divided difference": "newton",
  Lagrange: "secant",
  Trapezoidal: "newton",
  "Simpson's 1/3": "modsecant",
  Jacobi: "newton",
  "Gauss-Seidel": "secant",
};

export const methodColor = (method: string) => `var(--m-${METHOD_KEY[method] ?? "newton"})`;
