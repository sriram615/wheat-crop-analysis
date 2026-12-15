// Shapes returned by api/main.py. Keep in sync with build_payload() there.
export type Lang = "en" | "hi" | "pa";

export interface Score { name: string; display: string; score: number }

export interface Status {
  app: string;
  warning: string;
  four_class: { loaded: boolean; error: string | null; run_id: string; best_epoch: number | null;
    temperature: number; not_sure_below: number; classes: Score[]; warnings: string[] };
  yr19: { loaded: boolean; tried: boolean; error: string | null; run_id: string };
  ood: { on: boolean; error: string | null; method: string | null; T_shift: number | null };
  chat: { available: boolean; model: string };
  vision: { available: boolean; model: string | null };
  max_upload_mb: number;
  max_batch_files: number;
}

export interface Advice {
  label: string | null; what: string; do: string[]; prevent: string[];
  helpline: string; kcc_number: string; sources: { name: string; url: string }[];
}

export interface SecondOpinion {
  label: string; local: string; confidence: "low" | "medium" | "high"; what_i_see: string;
  other_name: string | null; model: string; verdict: "agree" | "disagree" | "unclear";
}

export interface FourResult {
  state: "answered" | "not_sure" | "unfamiliar";
  label: string; display: string; local: string; top_score: number; threshold: number;
  scores: Score[]; familiar_scores: Score[] | null;
  safety: { T_shift: number; ood_score: number; ood_threshold: number } | null;
  preview: string | null; heatmap: string | null; grid: string; input: string;
}

export interface ScanResult {
  label: string; display: string; local: string; changed: boolean; reason: string; pieces: number;
  piece_counts: Record<string, number>; strong: Record<string, number>; image: string;
}

export interface Yr19Result {
  error?: string; top?: string; display?: string; scores?: Score[]; preview?: string | null;
  heatmap?: string | null; grid?: string; input?: string; four_says_yellow_rust?: boolean;
}

export interface Analysis {
  id: string; name: string; adjusted: boolean;
  image: { width: number; height: number; format: string; src: string };
  quality: { ok: boolean; warnings: string[]; blur: number; brightness: number; contrast: number; clipped: number } | null;
  four: FourResult | null; scan: ScanResult | null; yr19: Yr19Result | null;
  final_label?: string | null; advice: Advice | null; second_opinion?: SecondOpinion;
}

export interface Sample { file: string; group: string; label: string; url: string; thumb: string }

export interface Dashboard {
  locked_test: { set: string; images: number; v1: number; v2: number; v2_macro_f1: number }[];
  mean_source_tests: { images: number; v1_accuracy: number; v2_accuracy: number; v2_ece: number };
  web_ece: number;
  leave_one_out: { set: string; images: number; accuracy: number }[];
  train_counts: Record<string, Record<string, number>>;
  train_total: number;
  web_by_class: { cls: string; correct: number; photos: number; note: string }[];
  yr19_test: { images: number; accuracy: number; macro_f1: number; ethiopia_specificity: number };
  datasets: { name: string; source: string; licence: string }[];
  limits: string;
  four_class: { run_id: string; temperature: number; not_sure_below: number };
  yr19: { run_id: string };
}

export type BatchRow = Record<string, string | number | boolean | null> & {
  image: string; error: string; status_label: string; thumb: string | null;
};

export interface BatchStatus {
  id: string; total: number; done: number; current: string; finished: boolean; error: string | null;
  seconds: number; rows?: BatchRow[]; class_names?: { name: string; display: string }[];
}

export interface AnalyzeOptions {
  yr19: boolean; heatmaps: boolean; leafScan: boolean;
  rotate: 0 | 90 | 180 | 270; crop: { left: number; right: number; top: number; bottom: number };
}
