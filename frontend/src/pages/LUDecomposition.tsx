import { useState } from "react";
import { Eraser } from "lucide-react";
import { topics, type LUResult } from "../api";
import { short } from "../chart";
import {
  Decimals,
  Empty,
  ErrorPanel,
  ExampleSelect,
  Matrix,
  MatrixField,
  PageHead,
  Panel,
  TextField,
  Vector,
  useCalc,
  useShortcuts,
} from "../components/Page";

const EXAMPLES = [
  { label: "3 equations (textbook, x = 3, −2.5, 7)", a: "3 -0.1 -0.2\n0.1 7 -0.3\n0.3 -0.2 10", b: "7.85, -19.3, 71.4" },
  { label: "3 equations (x = 1, 2, 3)", a: "2 1 1\n4 3 3\n8 7 9", b: "7, 19, 49" },
  { label: "4 equations (x = 1, 2, −1, 1)", a: "10 -1 2 0\n-1 11 -1 3\n2 -1 10 -1\n0 3 -1 8", b: "6, 25, -11, 15" },
];

type Inputs = { a: string; b: string };
const BLANK: Inputs = { a: "", b: "" };

export function LUDecomposition({ active }: { active: boolean }) {
  const [form, setForm] = useState<Inputs>(BLANK);
  const [example, setExample] = useState("");
  const calc = useCalc(topics.lu);
  const set = (field: keyof Inputs) => (v: string) => setForm((f) => ({ ...f, [field]: v }));

  const run = () => calc.run(form);
  const clear = () => {
    setForm(BLANK);
    setExample("");
    calc.reset();
  };
  useShortcuts(active, { run, clear });

  const pick = (label: string) => {
    const ex = EXAMPLES.find((e) => e.label === label);
    setExample(label);
    if (ex) setForm({ a: ex.a, b: ex.b });
  };

  const r: LUResult | null = calc.result;

  return (
    <div className="page">
      <PageHead
        title="LU decomposition"
        lead="Split A into a lower triangular L and an upper triangular U with A = LU. Gauss elimination gives U, and its multipliers fill L. Then solve Ly = b forwards and Ux = y backwards."
        run="Solve"
      />
      <div className="workspace">
        <aside className="controls">
          <section className="group">
            <h2>System Ax = b</h2>
            <ExampleSelect examples={EXAMPLES} value={example} onPick={pick} />
            <MatrixField label="A" value={form.a} onChange={set("a")} placeholder={"2 1 1\n4 3 3\n8 7 9"} />
            <TextField label="b" value={form.b} onChange={set("b")} placeholder="7, 19, 49" />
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
          {r && (
            <>
              <div className="results">
                <div className="result">
                  <div className="result-head">
                    <span className="result-name">Solution</span>
                    <span className="status status-converged">Solved</span>
                  </div>
                  <dl className="result-lines solution">
                    {r.x.map((v, i) => (
                      <div key={i}>
                        <dt>x{i + 1}</dt>
                        <dd className="mono">{v}</dd>
                      </div>
                    ))}
                  </dl>
                  <p className="small muted">Check: the largest |Ax − b| is {short(r.check)}.</p>
                </div>
              </div>
              <Panel title="A = LU" aside={<Decimals value={calc.decimals} onChange={calc.setDecimals} />}>
                <div className="matrices">
                  <Matrix name="[A | b]" rows={r.a.map((row, i) => [...row, r.b[i]])} split={r.a.length} />
                  <Matrix name="L" rows={r.lower} />
                  <Matrix name="U" rows={r.upper} />
                </div>
              </Panel>
              <Panel title="Step 1: Gauss elimination gives U">
                {r.steps.length ? (
                  <ol className="steps">
                    {r.steps.map((s, k) => (
                      <li key={k}>
                        <p className="mono small">{s.text}</p>
                        <Matrix rows={s.matrix} mark={s.row} />
                      </li>
                    ))}
                  </ol>
                ) : (
                  <p className="small muted">A is already upper triangular, so there is nothing to eliminate.</p>
                )}
                <p className="small muted">Each multiplier m(ij) goes into L at row i, column j, with 1s on the diagonal.</p>
              </Panel>
              <Panel title="Step 2: forward substitution, Ly = b">
                <div className="matrices">
                  <Vector name="y" values={r.y} />
                </div>
                <p className="small muted">y1 = b1, then each yᵢ = bᵢ minus the earlier y values times row i of L.</p>
              </Panel>
              <Panel title="Step 3: back substitution, Ux = y">
                <div className="matrices">
                  <Vector name="x" values={r.x} />
                </div>
                <p className="small muted">Start from the last row: xₙ = yₙ / uₙₙ, then work upwards.</p>
              </Panel>
            </>
          )}
        </main>
      </div>
    </div>
  );
}
