// Thin typed client for the FastAPI backend. All requests go to the same origin (/api/...).
import type { Analysis, AnalyzeOptions, BatchStatus, Dashboard, Lang, Sample, SecondOpinion, Status } from "./types";

export class ApiError extends Error {}

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let msg = `${res.status} ${res.statusText}`;
    try {
      const body = await res.json();
      if (body?.detail) msg = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch { /* not JSON */ }
    throw new ApiError(msg);
  }
  return res.json() as Promise<T>;
}

const get = <T>(url: string) => fetch(url).then((r) => json<T>(r));
const post = <T>(url: string, body: unknown) =>
  fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
    .then((r) => json<T>(r));

export const api = {
  status: () => get<Status>("/api/status"),
  dashboard: () => get<Dashboard>("/api/dashboard"),
  i18n: () => get<{ langs: Record<string, string>; strings: Record<string, Record<string, string>>;
    classes: Record<string, Record<string, string>> }>("/api/i18n"),
  samples: () => get<Sample[]>("/api/samples"),

  analyze(source: { file?: File; sample?: string }, opts: AnalyzeOptions, lang: Lang) {
    const f = new FormData();
    if (source.file) f.append("file", source.file);
    if (source.sample) f.append("sample", source.sample);
    f.append("yr19", String(opts.yr19));
    f.append("heatmaps", String(opts.heatmaps));
    f.append("leaf_scan", String(opts.leafScan));
    f.append("rotate", String(opts.rotate));
    f.append("crop_left", String(opts.crop.left));
    f.append("crop_right", String(opts.crop.right));
    f.append("crop_top", String(opts.crop.top));
    f.append("crop_bottom", String(opts.crop.bottom));
    f.append("lang", lang);
    return fetch("/api/analyze", { method: "POST", body: f }).then((r) => json<Analysis>(r));
  },
  heatmap: (id: string, model: "four" | "yr19", cls: string) =>
    post<{ heatmap: string; preview: string }>("/api/heatmap", { id, model, cls }),
  suggestRotation: (id: string) => get<{ rotate: 0 | 90 | 180 | 270 }>(`/api/suggest-rotation?rid=${id}`),
  reportUrl: (id: string) => `/api/report/${id}.pdf`,
  advice: (label: string | null, lang: Lang) =>
    get<Analysis["advice"]>(`/api/advice?lang=${lang}${label ? `&label=${label}` : ""}`),
  visionPreview: (id: string) => get<{ kb: number; model: string }>(`/api/vision/preview?rid=${id}`),
  vision: (id: string, lang: Lang) => post<SecondOpinion>("/api/vision", { id, lang }),
  chatContext: (id: string) => get<{ context: string; model: string }>(`/api/chat/context?rid=${id}`),

  /** Streams the chat answer; calls onText with the growing answer. */
  async chat(id: string, lang: Lang, history: { role: "user" | "assistant"; content: string }[],
             onText: (full: string) => void): Promise<string> {
    const res = await fetch("/api/chat", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id, lang, history }),
    });
    if (!res.ok || !res.body) await json(res);
    const reader = res.body!.getReader();
    const dec = new TextDecoder();
    let full = "";
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      full += dec.decode(value, { stream: true });
      onText(full);
    }
    return full;
  },

  batchStart(files: File[], opts: { yr19: boolean; heatmaps: boolean; leafScan: boolean }) {
    const f = new FormData();
    files.forEach((file) => f.append("files", file));
    f.append("yr19", String(opts.yr19));
    f.append("heatmaps", String(opts.heatmaps));
    f.append("leaf_scan", String(opts.leafScan));
    return fetch("/api/batch", { method: "POST", body: f }).then((r) => json<{ id: string; total: number }>(r));
  },
  batchStatus: (id: string) => get<BatchStatus>(`/api/batch/${id}`),
  batchCsvUrl: (id: string) => `/api/batch/${id}/csv`,
  batchZipUrl: (id: string) => `/api/batch/${id}/zip`,
};
