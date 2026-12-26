const BASE = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

export type Label = "phishing" | "legitimate";
export interface Probabilities { phishing: number; legitimate: number }
export interface UrlFeature { name: string; label: string; value: number; contribution: number }
export interface Result {
  prediction_id: number; mode: string; model: string; label: Label; confidence: number;
  probabilities: Probabilities; threshold: number; uncertain: boolean; inference_ms: number;
  message: string; disclaimer: string;
  gradcam?: { original: string; heatmap: string; overlay: string; target: string };
  url_explanation?: { method: string; unit: string; features: UrlFeature[] };
  modality_contributions?: { image: number; url: number; baseline_probability: number; raw_probability: number; method: string };
  unimodal?: Record<string, { label: Label; confidence: number; model: string }>;
}
export interface HistoryItem {
  id: number; created_at: string; mode: string; url: string | null; label: Label;
  probability_phishing: number; confidence: number; inference_ms: number; feedback: string | null;
  details?: Result;
}
export interface Statistics {
  total: number; by_label: Record<string, number>; by_mode: Record<string, number>;
  feedback: Record<string, number>; mean_inference_ms: number | null;
}
export type Metrics = Record<string, number | null>;
export interface ModelInfo {
  framework: string; classes: string[]; input: string; available: Record<string, boolean>;
  training: null | { smoke: boolean; models: Record<string, Metrics>; best_model: string | null; url_model: string;
    dataset: { source: string; raw_images: number; raw_urls: number; paired: boolean }; versions: Record<string, string> };
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try { response = await fetch(BASE + path, init); }
  catch { throw new Error("Cannot reach the API. Is the backend running?"); }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(typeof body?.detail === "string" ? body.detail : `Request failed (${response.status}).`);
  }
  return (response.status === 204 ? undefined : await response.json()) as T;
}
const json = (body: unknown): RequestInit => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
const form = (file: File, url?: string): RequestInit => {
  const data = new FormData();
  data.append("file", file);
  if (url) data.append("url", url);
  return { method: "POST", body: data };
};

export const api = {
  predictImage: (f: File) => request<Result>("/predict/image", form(f)),
  predictUrl: (url: string) => request<Result>("/predict/url", json({ url })),
  predictBoth: (f: File, url: string) => request<Result>("/predict/multimodal", form(f, url)),
  history: (q: URLSearchParams) => request<{ total: number; items: HistoryItem[] }>(`/history?${q}`),
  item: (id: number) => request<HistoryItem>(`/history/${id}`),
  remove: (id: number) => request<void>(`/history/${id}`, { method: "DELETE" }),
  statistics: () => request<Statistics>("/statistics"),
  modelInfo: () => request<ModelInfo>("/model-info"),
  feedback: (prediction_id: number, verdict: "correct" | "incorrect") => request("/feedback", json({ prediction_id, verdict })),
  exportUrl: `${BASE}/history/export.csv`,
};
