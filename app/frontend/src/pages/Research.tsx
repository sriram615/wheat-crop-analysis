// Results dashboard: reported numbers from wheat_app/results.py (nothing is computed here).
import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, LabelList, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../lib/api";
import type { Dashboard } from "../lib/types";
import { Card, CardHeader, Spinner, Stat, Tabs } from "../components/ui";

// Validated with the dataviz palette checker (CVD-safe adjacent order for the stacked bar).
const V1 = "#78716c", V2 = "#166534", WARN = "#b91c1c";
const CLASS_ORDER = [["Healthy", "#15803d"], ["Other", "#2f6fb3"], ["Yellow rust", "#d97706"], ["Septoria", "#9a3412"]] as const;
const axis = { stroke: "#a8a29e", fontSize: 12, tickLine: false, axisLine: false };
const fmt = (v: unknown) => (typeof v === "number" ? v.toFixed(2) : String(v));

type View = "v1v2" | "unseen" | "web" | "train";

export default function Research() {
  const [d, setD] = useState<Dashboard | null>(null);
  const [view, setView] = useState<View>("v1v2");
  useEffect(() => { api.dashboard().then(setD); }, []);
  if (!d) return <div className="flex justify-center py-20"><Spinner className="size-8" /></div>;

  const web = d.locked_test[d.locked_test.length - 1];
  const lockedData = d.locked_test.map((r) => ({ name: `${r.set.replace(" (Zenodo)", "")} (${r.images.toLocaleString()})`, v1: r.v1, v2: r.v2 }));
  const looData = [
    { name: "Ethiopia, seen in training", acc: 0.988, kind: "seen" }, { name: "John Innes, seen in training", acc: 0.973, kind: "seen" },
    ...d.leave_one_out.map((r) => ({ name: `${r.set.replace(" (Zenodo)", "")}, left out`, acc: r.accuracy, kind: "unseen" })),
  ];
  const trainData = Object.entries(d.train_counts).map(([src, c]) => ({ name: src.replace(" (Zenodo)", ""), ...c }))
    .sort((a, b) => Object.values(b).reduce<number>((s, v) => s + (typeof v === "number" ? v : 0), 0) - Object.values(a).reduce<number>((s, v) => s + (typeof v === "number" ? v : 0), 0));

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">Results dashboard</h1>
        <p className="mt-1 max-w-3xl text-stone-600">Very good on photos like its training data, much weaker on unfamiliar photos. Numbers are
          from the locked test sets (Notebook 07, 6 Dec 2026); nothing here is recomputed by the app.</p>
      </div>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        <Stat label="Classes screened" value="4" hint="Healthy, yellow rust, Septoria, other" />
        <Stat label="Training images" value={d.train_total.toLocaleString()} hint="4 public datasets, de-duplicated" />
        <Stat label="Source test accuracy" value={d.mean_source_tests.v2_accuracy.toFixed(3)}
          hint={`+${(d.mean_source_tests.v2_accuracy - d.mean_source_tests.v1_accuracy).toFixed(3)} vs v1 · ${d.mean_source_tests.images.toLocaleString()} images`} />
        <Stat label="Unseen dataset" value={`${d.leave_one_out[0].accuracy.toFixed(2)}–${d.leave_one_out[1].accuracy.toFixed(2)}`} hint="Whole dataset left out of training" />
        <Stat label="Web photos" value={web.v2.toFixed(2)} tone="bad" hint={`${web.images} photos · overconfident (ECE ${d.web_ece.toFixed(2)})`} />
      </div>

      <Card>
        <div className="border-b border-stone-100 px-5 py-4">
          <Tabs value={view} onChange={setView} items={[
            { value: "v1v2", label: "v1 vs v2 by test set" }, { value: "unseen", label: "Unseen datasets" },
            { value: "web", label: "Web photos by class" }, { value: "train", label: "Training data" }]} />
        </div>
        <div className="px-3 py-5 sm:px-5">
          {view === "v1v2" && (<>
            <ResponsiveContainer width="100%" height={360}>
              <BarChart data={lockedData} layout="vertical" margin={{ left: 8, right: 40 }} barGap={2} barCategoryGap="22%">
                <CartesianGrid horizontal={false} stroke="#f0efed" />
                <XAxis type="number" domain={[0, 1]} {...axis} />
                <YAxis type="category" dataKey="name" width={150} {...axis} tick={{ fill: "#44403c", fontSize: 12 }} />
                <Tooltip formatter={fmt} cursor={{ fill: "#f5f5f4" }} />
                <Legend verticalAlign="top" height={32} iconType="circle" formatter={(v) => <span style={{ color: "#44403c", fontSize: 13 }}>{v}</span>} />
                <Bar dataKey="v1" name="v1 (Kaggle only)" fill={V1} radius={[0, 4, 4, 0]}><LabelList dataKey="v1" position="right" formatter={fmt} fontSize={11} fill="#57534e" /></Bar>
                <Bar dataKey="v2" name="v2 (final, 4 datasets)" fill={V2} radius={[0, 4, 4, 0]}><LabelList dataKey="v2" position="right" formatter={fmt} fontSize={11} fill="#1c1917" /></Bar>
              </BarChart>
            </ResponsiveContainer>
            <p className="px-2 text-xs text-stone-500">Locked test sets, the same images for both models. v1 was trained on Kaggle only, so it failed on the
              other datasets; v2 learned from all four. Web photos were never used in training or tuning.</p>
          </>)}
          {view === "unseen" && (<>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={looData} layout="vertical" margin={{ left: 8, right: 40 }}>
                <CartesianGrid horizontal={false} stroke="#f0efed" />
                <XAxis type="number" domain={[0, 1]} {...axis} />
                <YAxis type="category" dataKey="name" width={190} {...axis} tick={{ fill: "#44403c", fontSize: 12 }} />
                <Tooltip formatter={fmt} cursor={{ fill: "#f5f5f4" }} />
                <Bar dataKey="acc" name="Accuracy" radius={[0, 4, 4, 0]} shape={(p: any) => <rect x={p.x} y={p.y} width={p.width} height={p.height} rx={4} fill={p.payload.kind === "seen" ? V2 : WARN} />}>
                  <LabelList dataKey="acc" position="right" formatter={fmt} fontSize={11} fill="#1c1917" />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
            <p className="px-2 text-xs text-stone-500"><span className="font-medium text-brand-800">Green</span>: dataset seen in training.{" "}
              <span className="font-medium text-red-700">Red</span>: the model was retrained without that dataset and tested on it. This is the best
              guide to how it would do on photos from a new farm or camera.</p>
          </>)}
          {view === "web" && (
            <div className="space-y-3 px-2">
              {d.web_by_class.map((w) => (
                <div key={w.cls} className="grid items-center gap-2 sm:grid-cols-[140px_1fr_70px]">
                  <div className="text-sm font-medium">{w.cls}</div>
                  <div><div className="h-2.5 overflow-hidden rounded-full bg-stone-100"><div className="h-full rounded-full bg-brand-800" style={{ width: `${(w.correct / w.photos) * 100}%` }} /></div>
                    <div className="mt-1 text-xs text-stone-500">{w.note}</div></div>
                  <div className="text-right text-sm tabular-nums">{w.correct} / {w.photos}</div>
                </div>))}
              <p className="text-xs text-stone-500">35 Creative Commons and public-domain web photos. Overall accuracy {web.v2.toFixed(2)}; the model usually
                scored above 0.9 even when wrong, so a high score is not proof.</p>
            </div>
          )}
          {view === "train" && (<>
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={trainData} layout="vertical" margin={{ left: 8, right: 24 }}>
                <CartesianGrid horizontal={false} stroke="#f0efed" />
                <XAxis type="number" {...axis} />
                <YAxis type="category" dataKey="name" width={110} {...axis} tick={{ fill: "#44403c", fontSize: 12 }} />
                <Tooltip cursor={{ fill: "#f5f5f4" }} />
                <Legend verticalAlign="top" height={32} iconType="circle" formatter={(v) => <span style={{ color: "#44403c", fontSize: 13 }}>{v}</span>} />
                {CLASS_ORDER.map(([k, c]) => <Bar key={k} dataKey={k} stackId="a" fill={c} stroke="#fff" strokeWidth={2} />)}
              </BarChart>
            </ResponsiveContainer>
            <p className="px-2 text-xs text-stone-500">Training images per dataset and class. Sampling was balanced across datasets during training so
              Kaggle's size did not dominate.</p>
          </>)}
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-4">
        {[["1 · Upload", "Your photo", "One leaf, in focus, in daylight. JPEG or PNG up to 20 MB."],
          ["2 · Check", "Photo quality", "Warns about blur, dark or washed-out photos and tiny images. Never changes a score."],
          ["3 · Score", "ConvNeXt-Tiny v2", "Resized to 320 px and scored; temperature-calibrated, says 'not sure' below 0.30."],
          ["4 · Explain", "Heatmap + card", "Grad-CAM shows where the model looked. Download a PDF, or a batch CSV/ZIP."]].map(([n, h, p]) => (
          <Card key={n} className="p-5"><div className="text-xs font-bold uppercase tracking-wider text-brand-700">{n}</div>
            <div className="mt-1 font-semibold">{h}</div><p className="mt-1 text-sm text-stone-600">{p}</p></Card>))}
      </div>
      <Card>
        <CardHeader title="YellowRust19 category model (optional)" />
        <p className="px-5 py-4 text-sm text-stone-600">Trained on one Turkish field site; accuracy {d.yr19_test.accuracy.toFixed(3)} and macro-F1{" "}
          {d.yr19_test.macro_f1.toFixed(3)} on its {d.yr19_test.images} test images, Ethiopian specificity {d.yr19_test.ethiopia_specificity}. It describes how the
          plant reacts to rust, not how much of the leaf is diseased.</p>
      </Card>
    </div>
  );
}
