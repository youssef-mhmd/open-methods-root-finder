import { useState } from "react";
import { Eraser } from "lucide-react";
import { topics } from "../api";
import { methodColor } from "../chart";
import { XYChart } from "../components/XYChart";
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
  ["newton", "Newton's divided difference"],
  ["lagrange", "Lagrange"],
  ["both", "Both (compare)"],
];

// Textbook data: ln 2 from known values of ln x, and a rocket's velocity table.
const EXAMPLES = [
  { label: "ln 2 from ln 1 and ln 6 (straight line)", xs: "1, 6", ys: "0, 1.791759", x: "2" },
  { label: "ln 2 from ln 1, ln 4, ln 6 (quadratic)", xs: "1, 4, 6", ys: "0, 1.386294, 1.791759", x: "2" },
  { label: "ln 2 from ln 1, ln 4, ln 6, ln 5 (cubic)", xs: "1, 4, 6, 5", ys: "0, 1.386294, 1.791759, 1.609438", x: "2" },
  { label: "Rocket velocity at t = 16 s", xs: "10, 15, 20, 22.5", ys: "227.04, 362.78, 517.35, 602.97", x: "16" },
];

type Inputs = { xs: string; ys: string; x: string; method: string };
const BLANK: Inputs = { xs: "", ys: "", x: "", method: "newton" };

export function Interpolation({ active }: { active: boolean }) {
  const [form, setForm] = useState<Inputs>(BLANK);
  const [example, setExample] = useState("");
  const [tab, setTab] = useState(0);
  const calc = useCalc(topics.interpolate);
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
    if (ex) setForm((f) => ({ ...f, xs: ex.xs, ys: ex.ys, x: ex.x }));
  };

  const r = calc.result;
  const current = r?.results[Math.min(tab, r.results.length - 1)];

  return (
    <div className="page">
      <PageHead
        title="Interpolation"
        lead="Find the one polynomial that passes through every data point, then use it to estimate y at a new x. Both methods give the same polynomial, written two ways."
      />
      <div className="workspace">
        <aside className="controls">
          <section className="group">
            <h2>Data points</h2>
            <ExampleSelect examples={EXAMPLES} value={example} onPick={pick} />
            <TextField label="x values" value={form.xs} onChange={set("xs")} placeholder="1, 4, 6" hint="Split by commas or spaces." />
            <TextField label="y values" value={form.ys} onChange={set("ys")} placeholder="0, 1.386294, 1.791759" />
            <TextField label="Estimate y at x =" value={form.x} onChange={set("x")} placeholder="2" />
          </section>
          <section className="group">
            <h2>Method</h2>
            <Choice label="Method" options={METHODS} value={form.method} onChange={set("method")} />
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
          {!r && !calc.error && <Empty title="Enter the data points and press Calculate" text="Or choose an example to see a worked one." />}
          {r && (
            <>
              <div className="results">
                {r.results.map((m) => (
                  <div className="result" key={m.method}>
                    <div className="result-head">
                      <span className="dot" style={{ background: methodColor(m.method) }} />
                      <span className="result-name">{m.method}</span>
                    </div>
                    <div className="result-root mono">{m.value}</div>
                    <p className="small muted">
                      P({r.at.x}) with a polynomial of degree {r.degree}
                    </p>
                    <p className="small mono formula">{m.polynomial}</p>
                  </div>
                ))}
              </div>
              <Panel title="The polynomial">
                <p className="mono formula">{r.expanded}</p>
                <XYChart
                  lines={[{ x: r.curve.x, y: r.curve.y, color: "var(--text)", label: "P(x)" }]}
                  dots={[{ x: r.points.x, y: r.points.y, color: methodColor(r.results[0].method), label: "Data points" }]}
                  marker={{ x: r.at.x, y: r.at.y, label: `Estimate at x = ${r.at.x}` }}
                  empty=""
                />
              </Panel>
              <Panel title="Working" aside={<Decimals value={calc.decimals} onChange={calc.setDecimals} />}>
                <MethodTabs methods={r.results.map((m) => m.method)} current={tab} onPick={setTab} />
                {current && (
                  <>
                    <DataTable
                      table={current.table}
                      note={
                        current.terms
                          ? "The top entry of each column is a coefficient b0, b1, b2, … of the Newton form."
                          : "Each L(i)(x) is 1 at x(i) and 0 at the other points. The L(i) always add up to 1."
                      }
                    />
                    {current.terms && (
                      <DataTable table={current.terms} note={`Adding the last column gives P(${r.at.x}) = ${current.value}.`} />
                    )}
                  </>
                )}
              </Panel>
            </>
          )}
        </main>
      </div>
    </div>
  );
}
