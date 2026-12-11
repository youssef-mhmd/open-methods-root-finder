import { useCallback, useEffect, useRef, useState } from "react";
import {
  ChevronRight,
  Clapperboard,
  Download,
  Eraser,
  FileText,
  FolderOpen,
  Image,
  Monitor,
  Moon,
  Pause,
  Play,
  Sparkles,
  Sun,
  TriangleAlert,
} from "lucide-react";
import { api, ApiError, download, type Form, type Meta, type Parsed, type Solution, type VideoJob } from "./api";
import { methodColor } from "./chart";
import { isDark, useTheme, type ThemeChoice } from "./theme";
import { FunctionPlot } from "./components/FunctionPlot";
import { ConvergenceChart } from "./components/ConvergenceChart";
import { IterationTable } from "./components/IterationTable";

const THEMES: { value: ThemeChoice; label: string; Icon: typeof Sun }[] = [
  { value: "system", label: "System", Icon: Monitor },
  { value: "light", label: "Light", Icon: Sun },
  { value: "dark", label: "Dark", Icon: Moon },
];

const FUNCTION_HINT = "e.g.  x^3 - 2x - 5   e^-x = x   x sin x   |x| - 1";
// Insert buttons under f(x): (label, text before the cursor, text after it). A selection is wrapped.
const KEYPAD: [string, string, string][] = [
  ["x²", "^2", ""], ["xⁿ", "^", ""], ["√", "sqrt(", ")"], ["|x|", "abs(", ")"], ["eˣ", "e^(", ")"], ["ln", "ln(", ")"],
  ["sin", "sin(", ")"], ["cos", "cos(", ")"], ["tan", "tan(", ")"], ["π", "pi", ""], ["( )", "(", ")"],
];
const NEEDS_X_PREV = new Set(["secant", "bisection", "both", "all"]);
const NEEDS_DELTA = new Set(["modsecant", "all"]);
const PLAY_DELAY_MS = 700;
const PREVIEW_DELAY_MS = 250;

type Tab = "iterations" | "comparison" | "discussion" | "videos";
type Status = { text: string; tone: "ok" | "error" | "plain" } | null;

const numText = (v: number) => String(Number(v.toPrecision(6)));

export function App() {
  const [theme, setTheme] = useTheme();
  const [meta, setMeta] = useState<Meta | null>(null);
  const [form, setForm] = useState<Form | null>(null);
  const [editDerivative, setEditDerivative] = useState(false);
  const [derivativeText, setDerivativeText] = useState("");
  const [preview, setPreview] = useState<Parsed | null>(null);
  const [example, setExample] = useState("");
  const [suggestMsg, setSuggestMsg] = useState("");
  const [solution, setSolution] = useState<Solution | null>(null);
  const [shownForm, setShownForm] = useState<Form | null>(null); // the inputs behind what is on screen
  const [error, setError] = useState<string | null>(null);
  const [decimals, setDecimals] = useState(6);
  const [playing, setPlaying] = useState(false);
  const [tab, setTab] = useState<Tab>("iterations");
  const [methodTab, setMethodTab] = useState(0);
  const [exportStatus, setExportStatus] = useState<Status>(null);
  const [quality, setQuality] = useState("low");
  const [job, setJob] = useState<VideoJob | null>(null);
  const [videoStatus, setVideoStatus] = useState<Status>(null);

  // The starting values the app filled in itself (an example or a suggestion) and the f(x) they
  // belong to. Typing a new f(x) replaces them, but never values you typed yourself.
  const autoValues = useRef<[string, string, string] | null>(null);
  const suggestIndex = useRef(0);
  const step = useRef<{ key: string; count: number } | null>(null);
  const lastSteps = useRef<number | null>(null);
  const formRef = useRef<Form | null>(null);
  formRef.current = form;
  const fnInput = useRef<HTMLInputElement>(null);

  useEffect(() => {
    api.meta().then((m) => {
      setMeta(m);
      setForm(m.defaults);
    });
  }, []);

  const set = (field: keyof Form, value: string) => setForm((f) => (f ? { ...f, [field]: value } : f));

  /** The form as the server reads it: f'(x) only when "Edit" is ticked. */
  const sent = useCallback(
    (f: Form): Form => ({ ...f, derivative: editDerivative ? derivativeText : null }),
    [editDerivative, derivativeText],
  );

  // ----- suggestions -------------------------------------------------------------------

  const suggest = useCallback(async (auto: boolean) => {
    const f = formRef.current;
    if (!f) return;
    const text = f.function.trim();
    const same = autoValues.current !== null && autoValues.current[0] === text;
    const index = same && !auto ? suggestIndex.current + 1 : 0;
    try {
      const tip = await api.suggest(f.function, f.scan_from, f.scan_to, index);
      suggestIndex.current = index;
      if (tip.x0 === null || tip.x_prev === null) {
        setSuggestMsg(tip.message);
        return;
      }
      let message = (auto ? "Suggested: " : "") + tip.message;
      const switchMethod = !tip.bisection_ok && (f.method === "bisection" || f.method === "all");
      if (switchMethod) message += " Method set to Both (compare).";
      setForm((cur) =>
        cur
          ? {
              ...cur,
              x0: tip.x0!,
              x_prev: tip.x_prev!,
              max_iter: tip.max_iter,
              tol: meta!.defaults.tol,
              delta: meta!.defaults.delta,
              method: switchMethod ? "both" : cur.method,
            }
          : cur,
      );
      autoValues.current = [text, tip.x0, tip.x_prev];
      setSuggestMsg(message);
    } catch (e) {
      if (!auto) setSuggestMsg(e instanceof Error ? e.message : String(e));
    }
  }, [meta]);

  /** A new f(x), and the starting values are empty or were filled in by the app. */
  const shouldAutoSuggest = (f: Form) => {
    const x0 = f.x0.trim();
    const xp = f.x_prev.trim();
    if (autoValues.current === null) return !x0 && !xp;
    const [fn, ax0, axp] = autoValues.current;
    if (f.function.trim() === fn) return false;
    return (x0 === "" && xp === "") || (x0 === ax0 && xp === axp);
  };

  // live preview of f(x) and the automatic f'(x)
  const fnText = form?.function ?? "";
  useEffect(() => {
    if (!form) return;
    const timer = setTimeout(async () => {
      const parsed = await api.parse(fnText, editDerivative ? derivativeText : null).catch(() => null);
      setPreview(parsed);
      const f = formRef.current;
      if (parsed?.ok && f && f.function === fnText && shouldAutoSuggest(f)) suggest(true);
    }, PREVIEW_DELAY_MS);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fnText, editDerivative, derivativeText, form === null]);

  const loadExample = (label: string) => {
    const ex = meta?.examples.find((e) => e.label === label);
    if (!ex || !meta) return;
    setExample(label);
    setEditDerivative(false);
    const x0 = numText(ex.x0);
    const xp = numText(ex.x_prev);
    setForm((f) =>
      f
        ? { ...f, function: ex.function, method: ex.method, x0, x_prev: xp, delta: meta.defaults.delta, tol: meta.defaults.tol, max_iter: meta.defaults.max_iter }
        : f,
    );
    autoValues.current = [ex.function, x0, xp];
    setSuggestMsg("");
  };

  const insert = (before: string, after: string) => {
    const el = fnInput.current;
    if (!el || !form) return;
    const start = el.selectionStart ?? form.function.length;
    const end = el.selectionEnd ?? start;
    const selected = form.function.slice(start, end);
    const value = form.function.slice(0, start) + before + selected + after + form.function.slice(end);
    const caret = start + before.length + (selected ? selected.length + after.length : 0);
    set("function", value);
    requestAnimationFrame(() => {
      el.focus();
      el.setSelectionRange(caret, caret);
    });
  };

  // ----- solving and step mode ---------------------------------------------------------

  const run = useCallback(
    async (f: Form, steps: number | null, places = decimals): Promise<Solution | null> => {
      try {
        const s = await api.solve(f, steps, places);
        setSolution(s);
        setShownForm(f);
        setError(null);
        setExportStatus(null);
        lastSteps.current = steps;
        setMethodTab((n) => Math.min(n, s.results.length - 1));
        return s;
      } catch (e) {
        setSolution(null);
        setShownForm(null);
        setError(e instanceof ApiError ? e.message : "The server could not be reached. Is `uv run main.py` still running?");
        return null;
      }
    },
    [decimals],
  );

  const stopPlay = () => setPlaying(false);

  const solve = () => {
    if (!form) return;
    stopPlay();
    step.current = null;
    run(sent(form), null);
  };

  const keyOf = (f: Form) => JSON.stringify({ ...f, scan_from: "", scan_to: "" });

  /** Show one more iteration of each method. Resolves true when every iteration is shown. */
  const nextStep = useCallback(async (): Promise<boolean> => {
    const f = formRef.current;
    if (!f) return true;
    const s = sent(f);
    const key = keyOf(s);
    const count = step.current && step.current.key === key ? step.current.count : 0;
    const result = await run(s, count + 1);
    if (!result) return true;
    const total = result.steps.total;
    const shown = Math.min(count + 1, Math.max(total, 1));
    step.current = { key, count: shown };
    return shown >= total;
  }, [run, sent]);

  // Play: one step every PLAY_DELAY_MS until every iteration is shown
  useEffect(() => {
    if (!playing) return;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout>;
    const tick = async () => {
      const done = await nextStep();
      if (cancelled) return;
      if (done) setPlaying(false);
      else timer = setTimeout(tick, PLAY_DELAY_MS);
    };
    tick();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [playing, nextStep]);

  const togglePlay = () => {
    if (playing) return stopPlay();
    if (step.current && solution && !solution.steps.stepping) step.current = null; // fully shown: replay
    setPlaying(true);
  };

  const clear = () => {
    if (!meta) return;
    stopPlay();
    step.current = null;
    setForm((f) => (f ? { ...meta.defaults, method: f.method, scan_from: f.scan_from, scan_to: f.scan_to } : f));
    setEditDerivative(false);
    setDerivativeText("");
    setExample("");
    setSuggestMsg("");
    autoValues.current = null;
    setSolution(null);
    setShownForm(null);
    setError(null);
    setExportStatus(null);
  };

  // a new number of decimal places: format the same run again
  useEffect(() => {
    if (shownForm) run(shownForm, lastSteps.current, decimals);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [decimals]);

  // ----- export ------------------------------------------------------------------------

  const exportFile = async (kind: "csv" | "png" | "pdf") => {
    if (!solution || !shownForm) {
      setExportStatus({ text: "Nothing to export yet. Press Solve first.", tone: "error" });
      return;
    }
    try {
      const steps = solution.steps.stepping ? solution.steps.shown : null;
      const name = await download(kind, { ...shownForm, steps, decimals, dark: isDark() });
      setExportStatus({ text: `Downloaded ${name}`, tone: "ok" });
    } catch (e) {
      setExportStatus({ text: `Could not save: ${e instanceof Error ? e.message : e}`, tone: "error" });
    }
  };

  // ----- keyboard shortcuts ------------------------------------------------------------

  const handlers = useRef({ solve, clear, exportCsv: () => exportFile("csv") });
  handlers.current = { solve, clear, exportCsv: () => exportFile("csv") };
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const mod = e.ctrlKey || e.metaKey;
      const target = e.target as HTMLElement;
      if (e.key === "Enter" && !mod && !["BUTTON", "SELECT", "A", "VIDEO"].includes(target.tagName)) {
        e.preventDefault();
        handlers.current.solve();
      } else if (mod && e.key.toLowerCase() === "s") {
        e.preventDefault();
        handlers.current.exportCsv();
      } else if (mod && e.key.toLowerCase() === "l") {
        e.preventDefault();
        handlers.current.clear();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  // ----- videos ------------------------------------------------------------------------

  const rendering = job?.status === "rendering";
  const makeVideo = async () => {
    if (!form || rendering) return;
    try {
      const started = await api.startVideo(sent(form), quality);
      setJob(started);
      const noun = started.total === 1 ? "video" : "videos";
      setVideoStatus({ text: `Rendering ${started.total} ${noun}…`, tone: "plain" });
    } catch (e) {
      setVideoStatus({ text: e instanceof Error ? e.message : String(e), tone: "error" });
    }
  };

  useEffect(() => {
    if (!rendering || !job) return;
    const timer = setInterval(async () => {
      const j = await api.video(job.id).catch(() => null);
      if (!j) return;
      setJob(j);
      if (j.status === "rendering") {
        if (j.done) setVideoStatus({ text: `Rendering… ${j.done} of ${j.total} done`, tone: "plain" });
      } else if (j.status === "failed") {
        setVideoStatus({ text: `Video failed: ${j.error}`, tone: "error" });
      } else {
        const noun = j.videos.length === 1 ? "video" : "videos";
        const failed = j.failed.length ? ` (${j.failed.length} failed)` : "";
        setVideoStatus({ text: `Saved ${j.videos.length} ${noun} in ${j.seconds} s to ${j.folder_name}${failed}`, tone: "ok" });
        setTab("videos");
      }
    }, 500);
    return () => clearInterval(timer);
  }, [rendering, job]);

  if (!meta || !form) {
    return <div className="loading muted">Loading…</div>;
  }

  const method = form.method;
  const xPrevLabel = method === "bisection" ? "a" : method === "all" ? "x(-1) / a" : "x(-1)";
  const x0Label = method === "bisection" ? "b" : method === "all" ? "x0 / b" : "x0";
  const results = solution?.results ?? [];
  const current = results[Math.min(methodTab, results.length - 1)];
  const steps = solution?.steps;
  const hasVideos = job?.status === "done" && job.videos.length > 0;
  const derivativeValue = editDerivative ? derivativeText : (preview?.ok ? preview.derivative ?? "" : "");

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <svg width="22" height="16" viewBox="0 0 22 16" aria-hidden>
            <line x1="1" y1="10" x2="21" y2="10" className="mark-axis" />
            <path d="M2 15 C 7 14, 9 4, 20 1" className="mark-curve" />
            <circle cx="11.2" cy="10" r="2" className="mark-root" />
          </svg>
          <span>{meta.title}</span>
        </div>
        <div className="shortcuts small muted">
          <span><kbd>Enter</kbd> Solve</span>
          <span><kbd>Ctrl</kbd> <kbd>S</kbd> Export CSV</span>
          <span><kbd>Ctrl</kbd> <kbd>L</kbd> Clear</span>
        </div>
        <div className="theme" role="group" aria-label="Theme">
          {THEMES.map(({ value, label, Icon }) => (
            <button key={value} aria-pressed={theme === value} onClick={() => setTheme(value)} title={label}>
              <Icon size={16} strokeWidth={1.5} />
              {label}
            </button>
          ))}
        </div>
      </header>

      <div className="workspace">
        <aside className="controls">
          <section className="group">
            <h2>Function</h2>
            <label className="field">
              <span>Example</span>
              <select value={example} onChange={(e) => loadExample(e.target.value)}>
                <option value="">Choose an example…</option>
                {meta.examples.map((ex) => (
                  <option key={ex.label}>{ex.label}</option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>f(x)</span>
              <input
                ref={fnInput}
                className="mono"
                value={form.function}
                onChange={(e) => set("function", e.target.value)}
                placeholder="x^3 - 2x - 5"
                spellCheck={false}
                autoFocus
              />
            </label>
            <div className="keypad" aria-label="Insert into f(x)">
              {KEYPAD.map(([label, before, after]) => (
                <button key={label} className="key" tabIndex={-1} onMouseDown={(e) => e.preventDefault()} onClick={() => insert(before, after)}>
                  {label}
                </button>
              ))}
            </div>
            <p className={"preview small" + (preview && !preview.ok && form.function.trim() ? " warn" : "")}>
              {!form.function.trim() ? (
                <span className="muted">{FUNCTION_HINT}</span>
              ) : preview?.ok ? (
                <span className="mono">= {preview.inline}</span>
              ) : preview?.hint ? (
                <>
                  <TriangleAlert size={14} strokeWidth={1.5} /> {preview.hint}
                </>
              ) : null}
            </p>
            <div className="field">
              <span>f′(x)</span>
              <div className="with-toggle">
                <input
                  className="mono"
                  value={derivativeValue}
                  readOnly={!editDerivative}
                  onChange={(e) => setDerivativeText(e.target.value)}
                  spellCheck={false}
                  aria-label="f′(x)"
                />
                <label className="check">
                  <input
                    type="checkbox"
                    checked={editDerivative}
                    onChange={(e) => {
                      setEditDerivative(e.target.checked);
                      if (e.target.checked) setDerivativeText(preview?.derivative ?? "");
                    }}
                  />
                  Edit
                </label>
              </div>
            </div>
            {editDerivative && preview?.ok && preview.derivative_ok === false && (
              <p className="preview small warn">
                <TriangleAlert size={14} strokeWidth={1.5} /> Could not read this f′(x)
              </p>
            )}
          </section>

          <section className="group">
            <h2>Method</h2>
            <div className="methods" role="radiogroup" aria-label="Method">
              {Object.entries(meta.methods).map(([value, label]) => (
                <button
                  key={value}
                  role="radio"
                  aria-checked={method === value}
                  className={"method" + (method === value ? " on" : "")}
                  onClick={() => set("method", value)}
                >
                  {label}
                </button>
              ))}
            </div>
          </section>

          <section className="group">
            <h2>Parameters</h2>
            <div className="params">
              <label className="field">
                <span>{x0Label}</span>
                <input className="mono" value={form.x0} onChange={(e) => set("x0", e.target.value)} />
              </label>
              {NEEDS_X_PREV.has(method) && (
                <label className="field">
                  <span>{xPrevLabel}</span>
                  <input className="mono" value={form.x_prev} onChange={(e) => set("x_prev", e.target.value)} />
                </label>
              )}
              {NEEDS_DELTA.has(method) && (
                <label className="field">
                  <span>δ (fraction)</span>
                  <input className="mono" value={form.delta} onChange={(e) => set("delta", e.target.value)} />
                </label>
              )}
              <label className="field">
                <span>Tolerance (%)</span>
                <input className="mono" value={form.tol} onChange={(e) => set("tol", e.target.value)} />
              </label>
              <label className="field">
                <span>Max iterations</span>
                <input className="mono" value={form.max_iter} onChange={(e) => set("max_iter", e.target.value)} />
              </label>
            </div>
            <div className="scan">
              <span className="small muted">Scan from</span>
              <input className="mono tiny" value={form.scan_from} onChange={(e) => set("scan_from", e.target.value)} aria-label="Scan from" />
              <span className="small muted">to</span>
              <input className="mono tiny" value={form.scan_to} onChange={(e) => set("scan_to", e.target.value)} aria-label="Scan to" />
              <button className="btn small-btn" onClick={() => suggest(false)}>
                <Sparkles size={16} strokeWidth={1.5} />
                Suggest settings
              </button>
            </div>
            {suggestMsg && <p className="note small">{suggestMsg}</p>}
          </section>

          <section className="actions">
            <button className="btn primary" onClick={solve}>
              Solve
            </button>
            <button className="btn" onClick={() => nextStep()}>
              <ChevronRight size={16} strokeWidth={1.5} />
              Next step
            </button>
            <button className="btn" onClick={togglePlay}>
              {playing ? <Pause size={16} strokeWidth={1.5} /> : <Play size={16} strokeWidth={1.5} />}
              {playing ? "Pause" : "Play"}
            </button>
            <button className="btn quiet" onClick={clear}>
              <Eraser size={16} strokeWidth={1.5} />
              Clear
            </button>
          </section>

          <section className="group video">
            <h2>Video</h2>
            <div className="video-row">
              <button className="btn" onClick={makeVideo} disabled={rendering || !meta.video}>
                <Clapperboard size={16} strokeWidth={1.5} />
                {rendering ? "Rendering…" : "Make video"}
              </button>
              <select value={quality} onChange={(e) => setQuality(e.target.value)} aria-label="Video quality">
                {Object.entries(meta.qualities).map(([key, label]) => (
                  <option key={key} value={key}>
                    {label}
                  </option>
                ))}
              </select>
            </div>
            {!meta.video && <p className="note small">Videos need Manim. Install it with: uv sync</p>}
            {videoStatus && <p className={`note small tone-${videoStatus.tone}`}>{videoStatus.text}</p>}
          </section>
        </aside>

        <main className="main">
          {error ? (
            <div className="panel error-panel" role="alert">
              <TriangleAlert size={16} strokeWidth={1.5} />
              {error}
            </div>
          ) : results.length ? (
            <div className="results">
              {results.map((r) => (
                <div className="result" key={r.method}>
                  <div className="result-head">
                    <span className="dot" style={{ background: methodColor(r.method) }} />
                    <span className="result-name">{r.method}</span>
                    <span className={`status status-${r.summary.status.replace(" ", "-")}`}>{r.summary.status[0].toUpperCase() + r.summary.status.slice(1)}</span>
                  </div>
                  <div className="result-root mono">{r.root !== null ? r.summary.lines[0][1] : "—"}</div>
                  <dl className="result-lines">
                    {r.summary.lines
                      .filter(([k]) => k !== "root")
                      .map(([k, v]) => (
                        <div key={k}>
                          <dt>{k}</dt>
                          <dd className="mono">{v}</dd>
                        </div>
                      ))}
                  </dl>
                  <p className="small result-message">{r.summary.message}</p>
                  {r.summary.tip && <p className="small muted">{r.summary.tip}</p>}
                </div>
              ))}
            </div>
          ) : null}

          <div className="panel plot-panel">
            {steps?.stepping && (
              <div className="stepbar">
                <span className="meta">
                  Step {steps.shown} of {steps.total}
                </span>
                <div className="progress">
                  <div className="progress-fill" style={{ transform: `scaleX(${(steps.shown ?? 0) / Math.max(1, steps.total)})` }} />
                </div>
              </div>
            )}
            <FunctionPlot
              plot={solution?.plot ?? null}
              fn={shownForm?.function ?? ""}
              derivative={shownForm?.derivative ?? null}
              emptyTitle="Enter a function and press Solve"
            />
          </div>

          <div className="panel tabs-panel">
            <div className="tabbar" role="tablist">
              {(["iterations", "comparison", "discussion", ...(hasVideos ? ["videos"] : [])] as Tab[]).map((t) => (
                <button key={t} role="tab" aria-selected={tab === t} className={"tab" + (tab === t ? " on" : "")} onClick={() => setTab(t)}>
                  {t[0].toUpperCase() + t.slice(1)}
                </button>
              ))}
              {tab === "iterations" && (
                <label className="decimals small">
                  Decimal places
                  <input
                    type="number"
                    min={0}
                    max={15}
                    value={decimals}
                    onChange={(e) => setDecimals(Math.max(0, Math.min(15, Number(e.target.value) || 0)))}
                    className="mono tiny"
                  />
                </label>
              )}
            </div>

            {tab === "iterations" &&
              (current ? (
                <>
                  {results.length > 1 && (
                    <div className="subtabs">
                      {results.map((r, n) => (
                        <button key={r.method} className={"subtab" + (r === current ? " on" : "")} onClick={() => setMethodTab(n)}>
                          <span className="dot" style={{ background: methodColor(r.method) }} />
                          {r.method}
                        </button>
                      ))}
                    </div>
                  )}
                  <IterationTable result={current} />
                  {current.converged && (
                    <p className="small muted table-note">Digits of x(i+1) in full ink already match the root.</p>
                  )}
                </>
              ) : (
                <p className="muted empty">The iterations of each method appear here after Solve.</p>
              ))}

            {tab === "comparison" &&
              (results.length ? (
                <div className="compare">
                  <div className="table-wrap">
                    <table className="data compare-table">
                      <thead>
                        <tr>
                          {solution!.comparison.columns.map((c) => (
                            <th key={c}>{c}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {solution!.comparison.rows.map((row) => (
                          <tr key={row[0]}>
                            {row.map((cell, k) => (
                              <td key={k}>
                                {k === 0 ? (
                                  <span className="cell-method">
                                    <span className="dot" style={{ background: methodColor(cell) }} />
                                    {cell}
                                  </span>
                                ) : (
                                  cell
                                )}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <ConvergenceChart results={results} />
                </div>
              ) : (
                <p className="muted empty">Solve with Both (compare) or Compare all to compare the methods.</p>
              ))}

            {tab === "discussion" &&
              (solution?.discussion.length ? (
                <div className="discussion">
                  {solution.discussion.map((s) => (
                    <section key={s.heading}>
                      <h3>{s.heading}</h3>
                      <p>{s.body}</p>
                    </section>
                  ))}
                </div>
              ) : (
                <p className="muted empty">Solve with Both (compare) or Compare all to see a written comparison of the methods here.</p>
              ))}

            {tab === "videos" && job && hasVideos && (
              <div className="videos">
                <div className="videos-head">
                  <span className="small muted mono">{job.folder}</span>
                  <button className="btn quiet" onClick={() => api.openVideoFolder(job.id)}>
                    <FolderOpen size={16} strokeWidth={1.5} />
                    Open folder
                  </button>
                </div>
                <div className="video-grid">
                  {job.videos.map((name) => (
                    <figure key={name}>
                      <video src={`/api/video/${job.id}/${name}.mp4`} controls preload="metadata" />
                      <figcaption className="small mono">{name}.mp4</figcaption>
                    </figure>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="export-bar">
            <button className="btn" onClick={() => exportFile("csv")}>
              <Download size={16} strokeWidth={1.5} />
              Export CSV
            </button>
            <button className="btn" onClick={() => exportFile("png")}>
              <Image size={16} strokeWidth={1.5} />
              Save plot
            </button>
            <button className="btn" onClick={() => exportFile("pdf")}>
              <FileText size={16} strokeWidth={1.5} />
              Report PDF
            </button>
            {exportStatus && <span className={`small tone-${exportStatus.tone}`}>{exportStatus.text}</span>}
          </div>
        </main>
      </div>
    </div>
  );
}
