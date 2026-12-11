// The app shell: a sidebar with the seven course topics, and the page of the topic picked.
// Pages stay mounted once opened, so switching topics keeps what you typed and solved.
import { useEffect, useState } from "react";
import { Monitor, Moon, Sun } from "lucide-react";
import { api, errorText, type Meta } from "./api";
import { useTheme, type ThemeChoice } from "./theme";
import { Interpolation } from "./pages/Interpolation";
import { RootFinder } from "./pages/RootFinder";
import { Integration } from "./pages/Integration";
import { LinearSystems } from "./pages/LinearSystems";
import { LUDecomposition } from "./pages/LUDecomposition";
import { CurveFitting } from "./pages/CurveFitting";

const THEMES: { value: ThemeChoice; label: string; Icon: typeof Sun }[] = [
  { value: "system", label: "System", Icon: Monitor },
  { value: "light", label: "Light", Icon: Sun },
  { value: "dark", label: "Dark", Icon: Moon },
];

const TOPICS = [
  { id: "interpolation", label: "Interpolation", methods: "Newton's divided difference, Lagrange" },
  { id: "bisection", label: "Nonlinear equations", methods: "Bisection" },
  { id: "open-methods", label: "Open methods", methods: "Secant, Newton-Raphson" },
  { id: "integration", label: "Numerical integration", methods: "Trapezoidal, Simpson's" },
  { id: "linear-systems", label: "Systems of linear equations", methods: "Jacobi, Gauss-Seidel" },
  { id: "lu", label: "LU decomposition", methods: "Doolittle, with Gauss elimination" },
  { id: "curve-fitting", label: "Curve fitting", methods: "Linear and nonlinear" },
] as const;
type TopicId = (typeof TOPICS)[number]["id"];

const topicFromHash = (): TopicId => {
  const id = window.location.hash.replace(/^#\/?/, "");
  return TOPICS.some((t) => t.id === id) ? (id as TopicId) : "interpolation";
};

export function App() {
  const [theme, setTheme] = useTheme();
  const [meta, setMeta] = useState<Meta | null>(null);
  const [metaError, setMetaError] = useState<string | null>(null);
  const [topic, setTopic] = useState<TopicId>(topicFromHash);
  const [opened, setOpened] = useState<Set<TopicId>>(() => new Set([topicFromHash()]));

  useEffect(() => {
    api.meta().then(setMeta, (e) => setMetaError(errorText(e)));
  }, []);

  useEffect(() => {
    const onHash = () => setTopic(topicFromHash());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    setOpened((s) => (s.has(topic) ? s : new Set(s).add(topic)));
    const t = TOPICS.find((x) => x.id === topic)!;
    document.title = `${t.label} · ${meta?.title ?? "Numerical Methods"}`;
    window.scrollTo(0, 0);
  }, [topic, meta]);

  const page = (id: TopicId) => {
    const active = topic === id;
    switch (id) {
      case "interpolation":
        return <Interpolation active={active} />;
      case "bisection":
      case "open-methods":
        if (!meta) return <div className="loading muted">{metaError ?? "Loading…"}</div>;
        return <RootFinder meta={meta} variant={id === "bisection" ? "bisection" : "open"} active={active} />;
      case "integration":
        return <Integration active={active} />;
      case "linear-systems":
        return <LinearSystems active={active} />;
      case "lu":
        return <LUDecomposition active={active} />;
      case "curve-fitting":
        return <CurveFitting active={active} />;
    }
  };

  return (
    <div className="shell">
      <nav className="sidebar" aria-label="Topics">
        <div className="brand">
          <svg width="22" height="16" viewBox="0 0 22 16" aria-hidden>
            <line x1="1" y1="10" x2="21" y2="10" className="mark-axis" />
            <path d="M2 15 C 7 14, 9 4, 20 1" className="mark-curve" />
            <circle cx="11.2" cy="10" r="2" className="mark-root" />
          </svg>
          <span>{meta?.title ?? "Numerical Methods"}</span>
        </div>
        <ol className="topics">
          {TOPICS.map((t, n) => (
            <li key={t.id}>
              <a href={`#/${t.id}`} className={"topic" + (topic === t.id ? " on" : "")} aria-current={topic === t.id ? "page" : undefined}>
                <span className="topic-n mono">{n + 1}</span>
                <span className="topic-text">
                  <span className="topic-label">{t.label}</span>
                  <span className="topic-methods">{t.methods}</span>
                </span>
              </a>
            </li>
          ))}
        </ol>
        <div className="theme" role="group" aria-label="Theme">
          {THEMES.map(({ value, label, Icon }) => (
            <button key={value} aria-pressed={theme === value} onClick={() => setTheme(value)} title={label}>
              <Icon size={16} strokeWidth={1.5} />
              {label}
            </button>
          ))}
        </div>
      </nav>
      <div className="content">
        {TOPICS.filter((t) => opened.has(t.id)).map((t) => (
          <div key={t.id} hidden={topic !== t.id}>
            {page(t.id)}
          </div>
        ))}
      </div>
    </div>
  );
}
