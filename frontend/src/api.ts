// The JSON API in src/methods_root_finder/web/server.py

export type Form = {
  function: string;
  derivative: string | null; // null: the automatic f'(x)
  method: string;
  x0: string;
  x_prev: string;
  delta: string;
  tol: string;
  max_iter: string;
  scan_from: string;
  scan_to: string;
};

export type Example = { label: string; function: string; x0: number; x_prev: number; method: string };

export type Meta = {
  title: string;
  methods: Record<string, string>;
  examples: Example[];
  defaults: Form;
  qualities: Record<string, string>;
  video: boolean;
};

export type Summary = { status: string; message: string; lines: [string, string][]; tip: string | null };

export type MethodResult = {
  method: string;
  converged: boolean;
  root: number | null;
  columns: string[];
  rows: string[][];
  next: (number | null)[];
  errors: { iteration: number[]; error: number[] };
  summary: Summary;
};

export type StepLine = { points: [number | null, number | null][]; drop: number | null };

export type Plot = {
  x: [number, number];
  y: [number, number] | null;
  curve: { x: number[]; y: (number | null)[] };
  methods: { method: string; lines: StepLine[]; root: number | null }[];
  label: string;
};

export type Solution = {
  results: MethodResult[];
  comparison: { columns: string[]; rows: string[][] };
  discussion: { heading: string; body: string }[];
  plot: Plot;
  steps: { shown: number | null; total: number; stepping: boolean };
  derivative: string;
};

export type Parsed = { ok: boolean; hint: string; inline: string | null; derivative: string | null; derivative_ok?: boolean };

export type Suggestion = {
  x0: string | null;
  x_prev: string | null;
  max_iter: string;
  bisection_ok: boolean;
  message: string;
  roots: number;
};

export type VideoJob = {
  id: string;
  status: "rendering" | "done" | "failed";
  total: number;
  done: number;
  failed: string[];
  folder: string;
  folder_name: string;
  seconds: number | null;
  error: string | null;
  videos: string[];
};

export class ApiError extends Error {}

async function request<T>(url: string, body?: unknown): Promise<T> {
  const res = await fetch(url, {
    method: body === undefined ? "GET" : "POST",
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!res.ok) {
    let detail = `The server answered ${res.status}.`;
    try {
      const data = await res.json();
      if (typeof data.detail === "string") detail = data.detail;
    } catch {
      /* not JSON */
    }
    throw new ApiError(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  meta: () => request<Meta>("/api/meta"),
  parse: (fn: string, derivative: string | null) => request<Parsed>("/api/parse", { function: fn, derivative }),
  suggest: (fn: string, scanFrom: string, scanTo: string, index: number) =>
    request<Suggestion>("/api/suggest", { function: fn, scan_from: scanFrom, scan_to: scanTo, index }),
  solve: (form: Form, steps: number | null, decimals: number) =>
    request<Solution>("/api/solve", { ...form, steps, decimals }),
  sample: (fn: string, derivative: string | null, lo: number, hi: number) =>
    request<{ x: number[]; y: (number | null)[] }>("/api/sample", { function: fn, derivative, lo, hi }),
  startVideo: (form: Form, quality: string) => request<VideoJob>("/api/video", { ...form, quality }),
  video: (id: string) => request<VideoJob>(`/api/video/${id}`),
  openVideoFolder: (id: string) => request<{ ok: boolean }>(`/api/video/${id}/open`, {}),
};

/** Ask the server for a file and save it through the browser's download. */
export async function download(kind: "csv" | "png" | "pdf", body: unknown): Promise<string> {
  const res = await fetch(`/api/export/${kind}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    let detail = `The server answered ${res.status}.`;
    try {
      const data = await res.json();
      if (typeof data.detail === "string") detail = data.detail;
    } catch {
      /* not JSON */
    }
    throw new ApiError(detail);
  }
  const name = /filename="([^"]+)"/.exec(res.headers.get("Content-Disposition") ?? "")?.[1] ?? `export.${kind}`;
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  return name;
}
