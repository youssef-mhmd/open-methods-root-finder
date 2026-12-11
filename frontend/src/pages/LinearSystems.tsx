import { useState } from "react";
import { Eraser, TriangleAlert } from "lucide-react";
import { topics, type LinearSystemResult } from "../api";
import { methodColor } from "../chart";
import { ConvergenceChart } from "../components/ConvergenceChart";
import {
  Choice,
  DataTable,
  Decimals,
  Empty,
  ErrorPanel,
  ExampleSelect,
  MatrixField,
  MethodTabs,
  PageHead,
  Panel,
  TextField,
  useCalc,
  useShortcuts,
} from "../components/Page";

const METHODS: [string, string][] = [
  ["jacobi", "Jacobi"],
  ["gauss_seidel", "Gauss-Seidel"],
  ["both", "Both (compare)"],
];

const EXAMPLES = [
  { label: "3 equations (textbook, x = 3, −2.5, 7)", a: "3 -0.1 -0.2\n0.1 7 -0.3\n0.3 -0.2 10", b: "7.85, -19.3, 71.4", x0: "0, 0, 0" },
  { label: "4 equations (x = 1, 2, −1, 1)", a: "10 -1 2 0\n-1 11 -1 3\n2 -1 10 -1\n0 3 -1 8", b: "6, 25, -11, 15", x0: "0, 0, 0, 0" },
  { label: "2 equations, not diagonally dominant", a: "1 3\n4 1", b: "7, 6", x0: "0, 0" },
];

type Inputs = { a: string; b: string; x0: string; tol: string; max_iter: string; method: string };
const BLANK: Inputs = { a: "", b: "", x0: "", tol: "0.0001", max_iter: "100", method: "jacobi" };

export function LinearSystems({ active }: { active: boolean }) {
  const [form, setForm] = useState<Inputs>(BLANK);
  const [example, setExample] = useState("");
  const [tab, setTab] = useState(0);
  const calc = useCalc(topics.linearSystem);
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
    if (ex) setForm((f) => ({ ...f, a: ex.a, b: ex.b, x0: ex.x0 }));
  };

  const r: LinearSystemResult | null = calc.result;
  const current = r?.results[Math.min(tab, r.results.length - 1)];

  return (
    <div className="page">
      <PageHead
        title="Systems of linear equations"
        lead="Solve Ax = b by guessing x and improving it again and again. Jacobi works out every new xᵢ from the last full guess; Gauss-Seidel uses each new xᵢ as soon as it has it."
      />
      <div className="workspace">
        <aside className="controls">
          <section className="group">
            <h2>System Ax = b</h2>
            <ExampleSelect examples={EXAMPLES} value={example} onPick={pick} />
            <MatrixField label="A" value={form.a} onChange={set("a")} placeholder={"3 -0.1 -0.2\n0.1 7 -0.3\n0.3 -0.2 10"} />
            <TextField label="b" value={form.b} onChange={set("b")} placeholder="7.85, -19.3, 71.4" />
            <TextField label="Starting guess x(0)" value={form.x0} onChange={set("x0")} placeholder="0, 0, 0" hint="Leave it empty to start from zeros." />
          </section>
          <section className="group">
            <h2>Method</h2>
            <Choice label="Method" options={METHODS} value={form.method} onChange={set("method")} />
            <div className="params">
              <TextField label="Tolerance (%)" value={form.tol} onChange={set("tol")} />
              <TextField label="Max iterations" value={form.max_iter} onChange={set("max_iter")} />
            </div>
          </section>
          <section className="actions">
            <button className="btn primary" onClick={run}>
              Solve
            </button>
            <button className="btn quiet" onClick={clear}>
              <Eraser size={16} strokeWidth={1.5} />
              Clear
            </button>
          </section>
        </aside>

        <main className="main">
          {calc.error && <ErrorPanel text={calc.error} />}
          {!r && !calc.error && <Empty title="Enter A and b, then press Solve" text="Or choose an example to see a worked one." />}
          {r && current && (
            <>
              {!r.dominant && (
                <div className="panel note-panel">
                  <TriangleAlert size={16} strokeWidth={1.5} />
                  A is not diagonally dominant, so Jacobi and Gauss-Seidel may not converge.
                </div>
              )}
              <div className="results">
                {r.results.map((m) => (
                  <div className="result" key={m.method}>
                    <div className="result-head">
                      <span className="dot" style={{ background: methodColor(m.method) }} />
                      <span className="result-name">{m.method}</span>
                      <span className={`status ${m.converged ? "status-converged" : "status-failed"}`}>{m.converged ? "Converged" : "Failed"}</span>
                    </div>
                    {m.x ? (
                      <dl className="result-lines solution">
                        {m.x.map((v, i) => (
                          <div key={i}>
                            <dt>x{i + 1}</dt>
                            <dd className="mono">{v}</dd>
                          </div>
                        ))}
                      </dl>
                    ) : (
                      <div className="result-root mono">—</div>
                    )}
                    <p className="small result-message">{m.message}</p>
                  </div>
                ))}
              </div>
              <Panel title="Iterations" aside={<Decimals value={calc.decimals} onChange={calc.setDecimals} />}>
                <MethodTabs methods={r.results.map((m) => m.method)} current={tab} onPick={setTab} />
                <DataTable table={current.table} note="εᵢ = |(xᵢ new − xᵢ old) / xᵢ new| × 100 %. The method stops when every εᵢ is below the tolerance." />
              </Panel>
              <Panel title="Error at each iteration">
                <ConvergenceChart results={r.results} emptyText="No errors to draw yet." />
              </Panel>
            </>
          )}
        </main>
      </div>
    </div>
  );
}
