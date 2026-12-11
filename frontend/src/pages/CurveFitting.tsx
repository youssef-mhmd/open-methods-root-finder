import { useState } from "react";
import { Eraser } from "lucide-react";
import { topics, type FitResult } from "../api";
import { XYChart } from "../components/XYChart";
import {
  Choice,
  DataTable,
  Decimals,
  Empty,
  ErrorPanel,
  ExampleSelect,
  PageHead,
  Panel,
  TextField,
  useCalc,
  useShortcuts,
} from "../components/Page";

const MODELS: [string, string][] = [
  ["linear", "Straight line"],
  ["polynomial", "Polynomial"],
  ["exponential", "Exponential"],
  ["power", "Power"],
];

const MODEL_TEXT: Record<string, string> = {
  linear: "y = a0 + a1 x, by least squares.",
  polynomial: "y = a0 + a1 x + … + am xᵐ. The normal equations are solved with LU decomposition.",
  exponential: "y = a e^(bx). Taking ln y gives a straight line in x, which is fitted by least squares.",
  power: "y = a x^b. Taking log x and log y gives a straight line, which is fitted by least squares.",
};

const EXAMPLES = [
  { label: "Straight line (textbook, 7 points)", xs: "1 2 3 4 5 6 7", ys: "0.5 2.5 2 4 3.5 6 5.5", model: "linear", degree: "2" },
  { label: "Quadratic (textbook, 6 points)", xs: "0 1 2 3 4 5", ys: "2.1 7.7 13.6 27.2 40.9 61.1", model: "polynomial", degree: "2" },
  { label: "Exponential growth", xs: "0.4 0.8 1.2 1.6 2 2.3", ys: "800 975 1500 1950 2900 3600", model: "exponential", degree: "2" },
  { label: "Power law (textbook, 5 points)", xs: "1 2 3 4 5", ys: "0.5 1.7 3.4 5.7 8.4", model: "power", degree: "2" },
];

type Inputs = { xs: string; ys: string; model: string; degree: string };
const BLANK: Inputs = { xs: "", ys: "", model: "linear", degree: "2" };

export function CurveFitting({ active }: { active: boolean }) {
  const [form, setForm] = useState<Inputs>(BLANK);
  const [example, setExample] = useState("");
  const calc = useCalc(topics.fit);
  const set = (field: keyof Inputs) => (v: string) => setForm((f) => ({ ...f, [field]: v }));

  const run = () => calc.run(form);
  const clear = () => {
    setForm((f) => ({ ...BLANK, model: f.model, degree: f.degree }));
    setExample("");
    calc.reset();
  };
  useShortcuts(active, { run, clear });

  const pick = (label: string) => {
    const ex = EXAMPLES.find((e) => e.label === label);
    setExample(label);
    if (ex) setForm({ xs: ex.xs, ys: ex.ys, model: ex.model, degree: ex.degree });
  };

  const r: FitResult | null = calc.result;

  return (
    <div className="page">
      <PageHead
        title="Curve fitting"
        lead="Find the curve of a chosen shape that comes closest to the data, by making the sum of the squared misses as small as possible. Nonlinear shapes are turned into a straight line first."
        run="Fit"
      />
      <div className="workspace">
        <aside className="controls">
          <section className="group">
            <h2>Data</h2>
            <ExampleSelect examples={EXAMPLES} value={example} onPick={pick} />
            <TextField label="x values" value={form.xs} onChange={set("xs")} placeholder="1 2 3 4 5 6 7" hint="Split by commas or spaces." />
            <TextField label="y values" value={form.ys} onChange={set("ys")} placeholder="0.5 2.5 2 4 3.5 6 5.5" />
          </section>
          <section className="group">
            <h2>Model</h2>
            <Choice label="Model" options={MODELS} value={form.model} onChange={set("model")} />
            {form.model === "polynomial" && <TextField label="Degree m" value={form.degree} onChange={set("degree")} />}
            <p className="small note">{MODEL_TEXT[form.model]}</p>
          </section>
          <section className="actions">
            <button className="btn primary" onClick={run}>
              Fit
            </button>
            <button className="btn quiet" onClick={clear}>
              <Eraser size={16} strokeWidth={1.5} />
              Clear
            </button>
          </section>
        </aside>

        <main className="main">
          {calc.error && <ErrorPanel text={calc.error} />}
          {!r && !calc.error && <Empty title="Enter the data and press Fit" text="Or choose an example to see a worked one." />}
          {r && (
            <>
              <div className="results">
                <div className="result wide">
                  <div className="result-head">
                    <span className="result-name">Best fit</span>
                  </div>
                  <div className="result-root mono">{r.equation}</div>
                  <dl className="result-lines">
                    <div>
                      <dt>r² (coefficient of determination)</dt>
                      <dd className="mono">{r.r2}</dd>
                    </div>
                    <div>
                      <dt>r (correlation coefficient)</dt>
                      <dd className="mono">{r.r}</dd>
                    </div>
                    {r.std_error && (
                      <div>
                        <dt>standard error s(y/x)</dt>
                        <dd className="mono">{r.std_error}</dd>
                      </div>
                    )}
                    <div>
                      <dt>St = Σ(y − ȳ)²</dt>
                      <dd className="mono">{r.st}</dd>
                    </div>
                    <div>
                      <dt>Sr = Σ(y − ŷ)²</dt>
                      <dd className="mono">{r.sr}</dd>
                    </div>
                  </dl>
                </div>
              </div>
              <Panel title="Fitted curve over the data">
                <XYChart
                  lines={[{ x: r.curve.x, y: r.curve.y, color: "var(--accent)", label: "Fitted curve" }]}
                  dots={[{ x: r.points.x, y: r.points.y, color: "var(--text)", label: "Data" }]}
                  empty=""
                />
              </Panel>
              <Panel title="Working" aside={<Decimals value={calc.decimals} onChange={calc.setDecimals} />}>
                <DataTable table={r.table} note="ŷ is the fitted value at each x, and y − ŷ is how far the curve misses that point." />
                {r.normal && (
                  <>
                    <h3 className="sub-head">Normal equations</h3>
                    <DataTable table={r.normal} />
                  </>
                )}
                <ol className="steps plain">
                  {r.steps.map((s) => (
                    <li key={s} className="mono small">
                      {s}
                    </li>
                  ))}
                </ol>
              </Panel>
            </>
          )}
        </main>
      </div>
    </div>
  );
}
