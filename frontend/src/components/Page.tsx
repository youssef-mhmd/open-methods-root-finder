// Pieces every topic page uses: the page heading, keyboard shortcuts, the result/error state of
// one calculation, small form controls, tables and matrices.
import { useEffect, useRef, useState, type ReactNode } from "react";
import { TriangleAlert } from "lucide-react";
import { errorText, type Table } from "../api";
import { methodColor } from "../chart";

export function PageHead({ title, lead, run = "Calculate", save }: { title: string; lead: string; run?: string; save?: string }) {
  return (
    <header className="page-head">
      <div>
        <h1>{title}</h1>
        <p className="lead">{lead}</p>
      </div>
      <div className="shortcuts small muted">
        <span>
          <kbd>Enter</kbd> {run}
        </span>
        {save && (
          <span>
            <kbd>Ctrl</kbd> <kbd>S</kbd> {save}
          </span>
        )}
        <span>
          <kbd>Ctrl</kbd> <kbd>L</kbd> Clear
        </span>
      </div>
    </header>
  );
}

/**
 * Enter runs the page, Ctrl+L clears it and Ctrl+S saves. Only the page on screen listens.
 * In a box with several lines Enter starts a new line, so Ctrl+Enter runs from there.
 */
export function useShortcuts(active: boolean, actions: { run: () => void; clear: () => void; save?: () => void }) {
  const ref = useRef(actions);
  ref.current = actions;
  useEffect(() => {
    if (!active) return;
    const onKey = (e: KeyboardEvent) => {
      const mod = e.ctrlKey || e.metaKey;
      const tag = (e.target as HTMLElement).tagName;
      if (e.key === "Enter" && (mod || !["BUTTON", "SELECT", "A", "TEXTAREA"].includes(tag))) {
        e.preventDefault();
        ref.current.run();
      } else if (mod && e.key.toLowerCase() === "s" && ref.current.save) {
        e.preventDefault();
        ref.current.save();
      } else if (mod && e.key.toLowerCase() === "l") {
        e.preventDefault();
        ref.current.clear();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [active]);
}

/** One calculation on the server: its result or error, and the decimal places to show. */
export function useCalc<B extends object, R>(call: (body: B & { decimals: number }) => Promise<R>) {
  const [result, setResult] = useState<R | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [decimals, setDecimals] = useState(6);
  const last = useRef<B | null>(null);

  const run = async (body: B, places = decimals) => {
    try {
      const r = await call({ ...body, decimals: places });
      setResult(r);
      setError(null);
      last.current = body;
    } catch (e) {
      setResult(null);
      setError(errorText(e));
      last.current = null;
    }
  };
  // a new number of decimal places: format the same inputs again
  const changeDecimals = (places: number) => {
    setDecimals(places);
    if (last.current) run(last.current, places);
  };
  const reset = () => {
    setResult(null);
    setError(null);
    last.current = null;
  };
  return { result, error, decimals, setDecimals: changeDecimals, run, reset };
}

export function ErrorPanel({ text }: { text: string }) {
  return (
    <div className="panel error-panel" role="alert">
      <TriangleAlert size={16} strokeWidth={1.5} />
      {text}
    </div>
  );
}

export function Empty({ title, text }: { title: string; text: string }) {
  return (
    <div className="panel empty-panel">
      <p className="empty-title">{title}</p>
      <p className="small muted">{text}</p>
    </div>
  );
}

export function Decimals({ value, onChange }: { value: number; onChange: (v: number) => void }) {
  return (
    <label className="decimals small">
      Decimal places
      <input
        type="number"
        min={0}
        max={15}
        value={value}
        onChange={(e) => onChange(Math.max(0, Math.min(15, Number(e.target.value) || 0)))}
        className="mono tiny"
      />
    </label>
  );
}

export function TextField({
  label,
  value,
  onChange,
  placeholder,
  hint,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
  hint?: string;
}) {
  return (
    <label className="field">
      <span>{label}</span>
      <input className="mono" value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} spellCheck={false} />
      {hint && <small className="hint">{hint}</small>}
    </label>
  );
}

export function MatrixField({ label, value, onChange, placeholder }: { label: string; value: string; onChange: (v: string) => void; placeholder?: string }) {
  const rows = Math.max(3, Math.min(10, value.split("\n").length));
  return (
    <label className="field">
      <span>{label}</span>
      <textarea className="mono" rows={rows} value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} spellCheck={false} />
      <small className="hint">One row per line, numbers split by spaces or commas. Ctrl+Enter calculates from here.</small>
    </label>
  );
}

/** A row of buttons where one is chosen (the method or the model). */
export function Choice({ label, options, value, onChange }: { label: string; options: [string, string][]; value: string; onChange: (v: string) => void }) {
  return (
    <div className={"methods" + (options.length === 3 ? " three" : "")} role="radiogroup" aria-label={label}>
      {options.map(([v, text]) => (
        <button key={v} role="radio" aria-checked={value === v} className={"method" + (value === v ? " on" : "")} onClick={() => onChange(v)}>
          {text}
        </button>
      ))}
    </div>
  );
}

export function ExampleSelect({ examples, value, onPick }: { examples: { label: string }[]; value: string; onPick: (label: string) => void }) {
  return (
    <label className="field">
      <span>Example</span>
      <select value={value} onChange={(e) => onPick(e.target.value)}>
        <option value="">Choose an example…</option>
        {examples.map((ex) => (
          <option key={ex.label}>{ex.label}</option>
        ))}
      </select>
    </label>
  );
}

/** A table from the server. A last row that starts with Σ is shown as the sum row. */
export function DataTable({ table, note }: { table: Table; note?: string }) {
  return (
    <>
      <div className="table-wrap">
        <table className="data">
          <thead>
            <tr>
              {table.columns.map((c, k) => (
                <th key={k}>{c}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {table.rows.map((row, n) => (
              <tr key={n} className={row[0] === "Σ" ? "sum" : undefined}>
                {row.map((cell, k) => (
                  <td key={k}>{cell}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {note && <p className="small muted table-note">{note}</p>}
    </>
  );
}

/** A matrix in brackets. `split` draws the bar of an augmented matrix [A | b] before that column. */
export function Matrix({ rows, name, split, mark }: { rows: string[][]; name?: string; split?: number; mark?: number }) {
  const cols = rows[0]?.length ?? 0;
  return (
    <div className="matrix-block">
      {name && <span className="matrix-name mono">{name} =</span>}
      <div className="matrix mono" style={{ gridTemplateColumns: `repeat(${cols}, auto)` }}>
        {rows.flatMap((row, i) =>
          row.map((cell, j) => (
            <span key={`${i}-${j}`} className={(j === split ? "aug" : "") + (i === mark ? " marked" : "")}>
              {cell}
            </span>
          )),
        )}
      </div>
    </div>
  );
}

/** A column vector, e.g. x = [3, −2.5, 7]. */
export function Vector({ name, values }: { name: string; values: string[] }) {
  return <Matrix name={name} rows={values.map((v) => [v])} />;
}

/** Method sub-tabs above a table, each with its colour dot. */
export function MethodTabs({ methods, current, onPick }: { methods: string[]; current: number; onPick: (n: number) => void }) {
  if (methods.length < 2) return null;
  return (
    <div className="subtabs">
      {methods.map((m, n) => (
        <button key={m} className={"subtab" + (n === current ? " on" : "")} onClick={() => onPick(n)}>
          <span className="dot" style={{ background: methodColor(m) }} />
          {m}
        </button>
      ))}
    </div>
  );
}

export function Panel({ title, children, aside }: { title: string; children: ReactNode; aside?: ReactNode }) {
  return (
    <section className="panel stack">
      <div className="panel-head">
        <h2>{title}</h2>
        {aside}
      </div>
      {children}
    </section>
  );
}
