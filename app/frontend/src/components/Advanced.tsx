// Everything beyond the simple result: options, crop/rotate, scores, heatmaps, leaf scan, YellowRust19, photo check.
import { useEffect, useState } from "react";
import { Crop, RotateCw } from "lucide-react";
import type { Analysis, AnalyzeOptions, Status } from "../lib/types";
import { api } from "../lib/api";
import { YR19_SCALE } from "../lib/classes";
import { Alert, Badge, Button, Switch, Tabs } from "./ui";
import { ScoreBars } from "./ScoreBars";
import { HeatmapViewer } from "./HeatmapViewer";
import { cn } from "../lib/cn";

function Section({ title, children, right }: { title: string; children: React.ReactNode; right?: React.ReactNode }) {
  return (
    <section className="space-y-3">
      <div className="flex items-center justify-between gap-3">
        <h4 className="text-sm font-semibold text-stone-900">{title}</h4>{right}
      </div>
      {children}
    </section>
  );
}

export function OptionsPanel({ opts, setOpts, busy }: { opts: AnalyzeOptions; setOpts: (o: AnalyzeOptions) => void; busy: boolean }) {
  return (
    <div className="grid gap-4 sm:grid-cols-3">
      <Switch checked={opts.heatmaps} disabled={busy} onChange={(v) => setOpts({ ...opts, heatmaps: v })}
        label="Heatmaps (Grad-CAM)" hint="Shows which regions most influenced each score." />
      <Switch checked={opts.leafScan} disabled={busy} onChange={(v) => setOpts({ ...opts, leafScan: v })}
        label="Scan the whole photo for leaves" hint="For whole-plant or field photos. Adds a few seconds." />
      <Switch checked={opts.yr19} disabled={busy} onChange={(v) => setOpts({ ...opts, yr19: v })}
        label="YellowRust19 category" hint="Separate six-category host-response model. Not a disease percentage." />
    </div>
  );
}

export function CropRotate({ opts, setOpts, id, busy }: { opts: AnalyzeOptions; setOpts: (o: AnalyzeOptions) => void; id: string; busy: boolean }) {
  const [draft, setDraft] = useState(opts);
  useEffect(() => setDraft(opts), [opts]);
  const edges = [["left", "Trim left"], ["right", "Trim right"], ["top", "Trim top"], ["bottom", "Trim bottom"]] as const;
  const changed = JSON.stringify(draft) !== JSON.stringify(opts);
  return (
    <div className="space-y-4">
      <p className="text-sm text-stone-600">Crop to the leaf and rotate it so it runs left to right. The adjusted image is what both
        models score. With no adjustment the original file is scored unchanged.</p>
      <div className="flex flex-wrap items-center gap-2">
        <span className="mr-1 flex items-center gap-1.5 text-sm text-stone-700"><RotateCw className="size-4" />Rotate</span>
        {([0, 90, 180, 270] as const).map((d) => (
          <button key={d} onClick={() => setDraft({ ...draft, rotate: d })}
            className={cn("rounded-md px-3 py-1 text-sm ring-1", draft.rotate === d ? "bg-brand-800 text-white ring-brand-800" : "bg-white ring-stone-300")}>{d}°</button>
        ))}
        <Button size="sm" variant="ghost" onClick={async () => setDraft({ ...draft, rotate: (await api.suggestRotation(id)).rotate })}>
          Make the leaf horizontal</Button>
      </div>
      <div className="grid gap-4 sm:grid-cols-4">
        {edges.map(([k, label]) => (
          <label key={k} className="text-sm text-stone-700">
            <div className="mb-1 flex justify-between"><span>{label}</span><span className="tabular-nums">{Math.round(draft.crop[k] * 100)}%</span></div>
            <input type="range" min={0} max={45} value={Math.round(draft.crop[k] * 100)} className="w-full accent-brand-700"
              onChange={(e) => setDraft({ ...draft, crop: { ...draft.crop, [k]: Number(e.target.value) / 100 } })} />
          </label>
        ))}
      </div>
      <div className="flex gap-2">
        <Button size="sm" disabled={!changed} loading={busy} onClick={() => setOpts(draft)}><Crop className="size-4" />Apply and re-score</Button>
        <Button size="sm" variant="outline" disabled={busy} onClick={() => setOpts({ ...opts, rotate: 0, crop: { left: 0, right: 0, top: 0, bottom: 0 } })}>Reset</Button>
      </div>
    </div>
  );
}

function Yr19Card({ r }: { r: Analysis }) {
  const y = r.yr19!;
  if (y.error) return <Alert tone="error">The YellowRust19 model is not available: {y.error}</Alert>;
  const scores = Object.fromEntries(y.scores!.map((s) => [s.name, s.score]));
  return (
    <div className="space-y-4">
      <p className="text-sm">Highest-scoring category: <b>{y.display}</b></p>
      <div className="grid grid-cols-3 gap-1.5 sm:grid-cols-6">
        {YR19_SCALE.map((c) => {
          const on = c.code === y.top;
          return (
            <div key={c.code} className={cn("rounded-lg p-2.5 text-xs", on ? "text-white ring-2 ring-stone-900" : "text-stone-800")}
              style={{ background: on ? c.color : `${c.color}1f`, border: on ? undefined : `1px solid ${c.color}55` }}>
              <div className="text-base font-bold">{c.code}</div>
              <div className="font-semibold">{c.name}</div>
              <div className="mt-1 leading-snug opacity-90">{c.desc}</div>
              <div className="mt-1.5 tabular-nums opacity-90">score {scores[c.code]?.toFixed(3)}</div>
            </div>
          );
        })}
      </div>
      <div className="flex justify-between text-xs text-stone-500"><span>← more resistant</span><span>more susceptible →</span></div>
      {!y.four_says_yellow_rust && (
        <Alert tone="warn">The four-class screen did not report yellow rust for this image. The two models were never validated as a
          pair, and this category estimate is only meaningful for yellow rust leaves.</Alert>
      )}
      <p className="text-xs leading-relaxed text-stone-500">These six categories are the YellowRust19 dataset's labels, recorded at one field
        site near Ankara, Türkiye. They are not a percentage of leaf area diseased and the scores are not the chance of each grade.
        Locked test (817 images): accuracy 0.747, macro-F1 0.688. Ethiopian specificity without retraining 0.195, so do not rely on it
        outside its source. The leaf should run left to right; this model is not given phone rotation correction.</p>
      <HeatmapViewer id={r.id} model="yr19" scores={y.scores!} defaultClass={y.top!} preview={y.preview ?? null}
        heatmap={y.heatmap ?? null} grid={y.grid!} input={y.input!} wide />
    </div>
  );
}

export function AdvancedDetails({ r, status }: { r: Analysis; status: Status | null }) {
  const four = r.four!;
  const [view, setView] = useState<"cautious" | "familiar">("cautious");
  const q = r.quality;
  return (
    <div className="space-y-8">
      <Section title="Four-class scores" right={<Badge tone={four.state === "answered" ? "green" : "amber"}>
        {four.state === "answered" ? four.display : four.state === "not_sure" ? "Not sure" : "Unfamiliar photo"}</Badge>}>
        {four.familiar_scores && (
          <Tabs value={view} onChange={setView} items={[{ value: "cautious", label: "Cautious scores" }, { value: "familiar", label: "Calibrated on familiar photos" }]} />
        )}
        <ScoreBars scores={view === "familiar" && four.familiar_scores ? four.familiar_scores : four.scores} highlight={four.label} />
        {four.state === "not_sure" && <Alert tone="info">No class scored at least {four.threshold.toFixed(2)}. The closest match is {four.display} ({four.top_score.toFixed(3)}).</Alert>}
        {four.state === "unfamiliar" && <Alert tone="warn">This photo looks unlike the leaf photos the model learned from, so the app is holding back
          its guess. The closest class would be {four.display}, but on photos like this the model is often wrong.</Alert>}
        {four.safety && <p className="text-xs text-stone-500">Cautious scores: temperature {four.safety.T_shift.toFixed(2)}, fitted on photos from
          datasets the model never saw. Unknown-photo score {four.safety.ood_score.toFixed(3)} (flagged above {four.safety.ood_threshold.toFixed(3)}).</p>}
        <p className="text-xs leading-relaxed text-stone-500">Held-out tests from its four training datasets reached accuracy 0.95 to 0.99; a dataset left
          out of training entirely scored 0.50 (Ethiopia) and 0.76 (John Innes Centre), and 35 web photos 0.49. Treat the estimate as a hint, not a result.</p>
      </Section>

      <Section title="Where the four-class model looked">
        <HeatmapViewer id={r.id} model="four" scores={four.scores} defaultClass={four.label} preview={four.preview}
          heatmap={four.heatmap} grid={four.grid} input={four.input} />
      </Section>

      {r.scan && (
        <Section title="Whole-photo leaf scan" right={<Badge tone={r.scan.changed ? "amber" : "stone"}>{r.scan.changed ? `Changed to ${r.scan.display}` : "Same result"}</Badge>}>
          <div className="grid gap-4 md:grid-cols-[3fr_2fr]">
            <img src={r.scan.image} alt="Leaf scan pieces" className="w-full rounded-lg ring-1 ring-stone-200" />
            <div className="space-y-2 text-sm text-stone-700">
              <p>{r.scan.reason} {r.scan.pieces} pieces scored.</p>
              <ul className="space-y-1">{Object.entries(r.scan.piece_counts).map(([k, v]) => (
                <li key={k} className="flex justify-between border-b border-stone-100 py-1"><span>{k}</span><span className="tabular-nums">{v}</span></li>))}</ul>
              <p className="text-xs text-stone-500">Outlined: pieces scoring yellow rust (amber) or Septoria (red) at 0.70 or more. A disease is
                reported when at least two pieces score it at 0.70 or more. On 35 web photos this changed one answer (0.49 to 0.51).</p>
            </div>
          </div>
        </Section>
      )}

      {r.yr19 && <Section title="YellowRust19 host-response category (separate model)"><Yr19Card r={r} /></Section>}

      {q && (
        <Section title="Photo check" right={<Badge tone={q.ok ? "green" : "amber"}>{q.ok ? "No problems" : `${q.warnings.length} warning${q.warnings.length > 1 ? "s" : ""}`}</Badge>}>
          <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
            {[["Sharpness", q.blur.toFixed(0), "below 40 looks blurry"], ["Brightness", `${q.brightness.toFixed(0)} / 255`, "45 to 215 is fine"],
              ["Contrast", q.contrast.toFixed(0), "below 18 is flat"], ["Pure black/white", `${(q.clipped * 100).toFixed(0)}%`, "above 25% is clipped"]].map(([k, v, h]) => (
              <div key={k} className="rounded-lg bg-stone-50 p-3 ring-1 ring-stone-200"><dt className="text-xs text-stone-500">{k}</dt>
                <dd className="text-lg font-semibold tabular-nums">{v}</dd><dd className="text-[11px] text-stone-500">{h}</dd></div>))}
          </dl>
          <p className="text-xs text-stone-500">General photography rules of thumb, not tuned on the project's data. They never change a score.</p>
        </Section>
      )}

      <Section title="Photo and model">
        <p className="text-xs leading-relaxed text-stone-500">
          {r.name} · {r.image.width}×{r.image.height} {r.image.format}{r.adjusted ? " · cropped/rotated in the app" : ""}<br />
          Four-class model {status?.four_class.run_id} (epoch {status?.four_class.best_epoch}), T = {status?.four_class.temperature.toFixed(3)},
          "not sure" below {status?.four_class.not_sure_below}. Unknown-photo check {status?.ood.on ? `on (${status.ood.method})` : "not installed"}.
        </p>
      </Section>
    </div>
  );
}

