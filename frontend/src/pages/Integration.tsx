import { useState } from "react";
import { Eraser } from "lucide-react";
import { topics, type IntegrationResult } from "../api";
import { methodColor } from "../chart";
import { XYChart, type ChartArea } from "../components/XYChart";
import {
  Choice,
  DataTable,
  Decimals,
  Empty,
  ErrorPanel,
  ExampleSelect,
  MethodTabs,
  PageHead,
  Panel,
  TextField,
  useCalc,
  useShortcuts,
} from "../components/Page";

const METHODS: [string, string][] = [
  ["trapezoidal", "Trapezoidal rule"],
  ["simpson", "Simpson's 1/3 rule"],
  ["both", "Both (compare)"],
];

const EXAMPLES = [
  { label: "Textbook polynomial from 0 to 0.8", function: "0.2 + 25x - 200x^2 + 675x^3 - 900x^4 + 400x^5", a: "0", b: "0.8", n: "4" },
  { label: "e^(-x²) from 0 to 1", function: "e^(-x^2)", a: "0", b: "1", n: "4" },
  { label: "1/x from 1 to 2 (gives ln 2)", function: "1/x", a: "1", b: "2", n: "6" },
  { label: "x² from 0 to 3 (exact answer 9)", function: "x^2", a: "0", b: "3", n: "6" },
];

type Inputs = { function: string; a: string; b: string; n: string; method: string };
const BLANK: Inputs = { function: "", a: "", b: "", n: "4", method: "trapezoidal" };

/** The shapes each rule really integrates: a trapezoid per panel, a parabola per pair of panels. */
function shapes(method: string, xs: number[], ys: number[], color: string): ChartArea[] {
  const out: ChartArea[] = [];
  if (method === "Trapezoidal") {
    for (let i = 0; i + 1 < xs.length; i++) {
      out.push({ points: [[xs[i], 0], [xs[i], ys[i]], [xs[i + 1], ys[i + 1]], [xs[i + 1], 0]], color });
    }
    return out;
  }
  for (let i = 0; i + 2 < xs.length; i += 2) {
    const [x0, x1, x2] = [xs[i], xs[i + 1], xs[i + 2]];
    const [y0, y1, y2] = [ys[i], ys[i + 1], ys[i + 2]];
    // the parabola through the three points, in Lagrange form
    const p = (x: number) =>
      (y0 * (x - x1) * (x - x2)) / ((x0 - x1) * (x0 - x2)) +
      (y1 * (x - x0) * (x - x2)) / ((x1 - x0) * (x1 - x2)) +
      (y2 * (x - x0) * (x - x1)) / ((x2 - x0) * (x2 - x1));
    const points: [number, number][] = [[x0, 0]];
    for (let k = 0; k <= 24; k++) {
      const x = x0 + ((x2 - x0) * k) / 24;
      points.push([x, p(x)]);
    }
    points.push([x2, 0]);
    out.push({ points, color });
  }
  return out;
}

export function Integration({ active }: { active: boolean }) {
  const [form, setForm] = useState<Inputs>(BLANK);
  const [example, setExample] = useState("");
  const [tab, setTab] = useState(0);
  const calc = useCalc(topics.integrate);
  const set = (field: keyof Inputs) => (v: string) => setForm((f) => ({ ...f, [field]: v }));

  const run = () => calc.run(form).then(() => setTab(0));
  const clear = () => {
    setForm((f) => ({ ...BLANK, method: f.method }));
    setExample("");
    calc.reset();
  };
  useShortcuts(active, { run, clear });

  const pick = (label: string) => {
    const ex = EXAMPLES.find((e) => e.label === label);
    setExample(label);
    if (ex) setForm((f) => ({ ...f, function: ex.function, a: ex.a, b: ex.b, n: ex.n }));
  };

  const r: IntegrationResult | null = calc.result;
  const current = r?.results[Math.min(tab, r.results.length - 1)];

  return (
    <div className="page">
      <PageHead
        title="Numerical integration"
        lead="Split [a, b] into n equal panels of width h. The trapezoidal rule joins the points with straight lines; Simpson's 1/3 rule fits a parabola through each pair of panels, so n must be even."
      />
      <div className="workspace">
        <aside className="controls">
          <section className="group">
            <h2>Integral</h2>
            <ExampleSelect examples={EXAMPLES} value={example} onPick={pick} />
            <TextField label="f(x)" value={form.function} onChange={set("function")} placeholder="e^(-x^2)" hint="e.g.  x^2 + 1   sin(x)/x   sqrt(x)   e^x" />
            <div className="params three">
              <TextField label="a (from)" value={form.a} onChange={set("a")} placeholder="0" />
              <TextField label="b (to)" value={form.b} onChange={set("b")} placeholder="1" />
              <TextField label="n (panels)" value={form.n} onChange={set("n")} placeholder="4" />
            </div>
          </section>
          <section className="group">
            <h2>Rule</h2>
            <Choice label="Rule" options={METHODS} value={form.method} onChange={set("method")} />
          </section>
          <section className="actions">
            <button className="btn primary" onClick={run}>
              Calculate
            </button>
            <button className="btn quiet" onClick={clear}>
              <Eraser size={16} strokeWidth={1.5} />
              Clear
            </button>
          </section>
        </aside>

        <main className="main">
          {calc.error && <ErrorPanel text={calc.error} />}
          {!r && !calc.error && <Empty title="Enter f(x), a, b and n, then press Calculate" text="Or choose an example to see a worked one." />}
          {r && current && (
            <>
              <div className="results">
                {r.results.map((m) => (
                  <div className="result" key={m.method}>
                    <div className="result-head">
                      <span className="dot" style={{ background: methodColor(m.method) }} />
                      <span className="result-name">{m.method}</span>
                    </div>
                    <div className="result-root mono">{m.value_text}</div>
                    <dl className="result-lines">
                      <div>
                        <dt>h</dt>
                        <dd className="mono">{m.h}</dd>
                      </div>
                      {m.error && (
                        <div>
                          <dt>error vs exact</dt>
                          <dd className="mono">{m.error}</dd>
                        </div>
                      )}
                    </dl>
                    <p className="small mono formula">{m.formula}</p>
                  </div>
                ))}
                {r.exact && (
                  <div className="result">
                    <div className="result-head">
                      <span className="result-name">Exact value</span>
                    </div>
                    <div className="result-root mono plain">{r.exact}</div>
                    <p className="small muted">Worked out to high precision by SymPy, only to measure the error.</p>
                  </div>
                )}
              </div>
              <Panel title={`Area under ${r.label}`}>
                <MethodTabs methods={r.results.map((m) => m.method)} current={tab} onPick={setTab} />
                <XYChart
                  lines={[{ x: r.curve.x, y: r.curve.y, color: "var(--text)", label: "f(x)" }]}
                  areas={shapes(current.method, current.xs, current.fxs, methodColor(current.method))}
                  dots={[{ x: current.xs, y: current.fxs, color: methodColor(current.method), label: current.method === "Trapezoidal" ? "Trapezoids" : "Parabolas" }]}
                  empty=""
                />
              </Panel>
              <Panel title="Working" aside={<Decimals value={calc.decimals} onChange={calc.setDecimals} />}>
                <MethodTabs methods={r.results.map((m) => m.method)} current={tab} onPick={setTab} />
                <DataTable
                  table={current.table}
                  note={
                    current.method === "Trapezoidal"
                      ? "Weights 1, 2, 2, …, 2, 1. Then I ≈ (h/2) × Σ."
                      : "Weights 1, 4, 2, 4, …, 2, 4, 1. Then I ≈ (h/3) × Σ."
                  }
                />
                <p className="mono formula">{current.formula}</p>
              </Panel>
            </>
          )}
        </main>
      </div>
    </div>
  );
}
