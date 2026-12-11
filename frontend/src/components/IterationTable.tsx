import type { MethodResult } from "../api";

/**
 * Decimal places of x(i+1) that already match the final root. The table shows those digits
 * in full ink and the rest muted, so you can watch the correct digits grow.
 */
function matchingDecimals(x: number | null, root: number | null): number {
  if (x === null || root === null) return 0;
  const diff = Math.abs(x - root);
  if (diff === 0) return 99;
  return Math.max(0, Math.floor(-Math.log10(diff / Math.max(1, Math.abs(root)) * 2)));
}

function Digits({ text, keep }: { text: string; keep: number }) {
  const dot = text.indexOf(".");
  if (dot < 0 || text.includes("e")) return <>{text}</>;
  const cut = Math.min(text.length, dot + 1 + keep);
  if (keep <= 0) return <span className="digits-wrong">{text}</span>;
  return (
    <>
      {text.slice(0, cut)}
      <span className="digits-wrong">{text.slice(cut)}</span>
    </>
  );
}

export function IterationTable({ result }: { result: MethodResult }) {
  const root = result.converged ? result.root : null;
  const nextCol = result.columns.findIndex((c) => c === "x(i+1)" || c === "x_r");
  return (
    <div className="table-wrap">
      <table className="data">
        <thead>
          <tr>
            {result.columns.map((c) => (
              <th key={c}>{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {result.rows.map((row, n) => (
            <tr key={n} className={n === result.rows.length - 1 ? "final" : undefined}>
              {row.map((cell, k) => (
                <td key={k}>
                  {k === nextCol && root !== null ? (
                    <Digits text={cell} keep={matchingDecimals(result.next[n], root)} />
                  ) : (
                    cell
                  )}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {!result.rows.length && <p className="muted small table-note">{result.summary.message}</p>}
    </div>
  );
}
