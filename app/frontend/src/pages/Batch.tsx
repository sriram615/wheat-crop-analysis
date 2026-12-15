// Score many photos at once: progress, a filterable table, CSV and ZIP (PDF card per photo).
import { useEffect, useMemo, useState } from "react";
import { Download, FileArchive, Images, Search, Trash2, X } from "lucide-react";
import { api } from "../lib/api";
import { useLang } from "../lib/i18n";
import { useStatus } from "../lib/useStatus";
import type { BatchStatus } from "../lib/types";
import { PhotoPicker } from "../components/PhotoPicker";
import { Alert, Badge, Button, Card, CardHeader, Stat, Switch } from "../components/ui";

const tone = (s: string) => (s === "Healthy" ? "green" : s === "Error" ? "red" : s === "Not sure" || s === "Unfamiliar photo" ? "stone" : "amber") as
  "green" | "red" | "stone" | "amber";

export default function Batch() {
  const { t } = useLang();
  const { status } = useStatus();
  const max = status?.max_batch_files ?? 100;
  const [files, setFiles] = useState<File[]>([]);
  const [opts, setOpts] = useState({ yr19: false, heatmaps: false, leafScan: false });
  const [job, setJob] = useState<BatchStatus | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [filter, setFilter] = useState("All");
  const [query, setQuery] = useState("");
  const [zipBusy, setZipBusy] = useState(false);

  useEffect(() => {
    if (!job || job.finished) return;
    const h = setTimeout(() => api.batchStatus(job.id).then(setJob).catch((e) => setErr(e.message)), 600);
    return () => clearTimeout(h);
  }, [job]);

  const start = async () => {
    setErr(null);
    try { const j = await api.batchStart(files, opts); setJob({ id: j.id, total: j.total, done: 0, current: "", finished: false, error: null, seconds: 0 }); }
    catch (e) { setErr((e as Error).message); }
  };
  const clear = () => { setFiles([]); setJob(null); setFilter("All"); setQuery(""); };

  const rows = job?.rows ?? [];
  const counts = useMemo(() => rows.reduce<Record<string, number>>((a, r) => { a[r.status_label] = (a[r.status_label] ?? 0) + 1; return a; }, {}), [rows]);
  const shown = rows.filter((r) => (filter === "All" || r.status_label === filter) && r.image.toLowerCase().includes(query.toLowerCase()));
  const hasCautious = rows.some((r) => r.cautious_confidence !== undefined);

  const downloadZip = async () => {
    setZipBusy(true);
    try {
      const res = await fetch(api.batchZipUrl(job!.id));
      if (!res.ok) throw new Error(await res.text());
      const blob = await res.blob();
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = res.headers.get("Content-Disposition")?.match(/filename="(.+)"/)?.[1] ?? "wheat_batch.zip";
      a.click(); URL.revokeObjectURL(a.href);
    } catch (e) { setErr((e as Error).message); } finally { setZipBusy(false); }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">{t("nav_batch")}</h1>
        <p className="mt-1 text-stone-600">Score a whole field visit at once. Each photo gets a result, a photo check and a PDF card. Up to {max} photos.</p>
      </div>
      {err && <Alert tone="error">{err}</Alert>}

      {!job && (
        <>
          {files.length === 0 ? <PhotoPicker multiple onFiles={(f) => setFiles(f)} /> : (
            <Card>
              <CardHeader icon={<Images className="size-5" />} title={`${files.length} photo${files.length > 1 ? "s" : ""} selected`}
                right={<Button size="sm" variant="ghost" onClick={clear}><X className="size-4" />Clear</Button>} />
              <div className="space-y-5 px-5 py-5">
                {files.length > max && <Alert tone="error">{files.length} photos selected. Please score at most {max} at a time.</Alert>}
                <div className="flex max-h-40 flex-wrap gap-1.5 overflow-y-auto">
                  {files.map((f) => <Badge key={f.name + f.size}>{f.name}</Badge>)}
                </div>
                <div className="grid gap-4 sm:grid-cols-3">
                  <Switch checked={opts.leafScan} onChange={(v) => setOpts({ ...opts, leafScan: v })} label="Scan each whole photo for leaves" hint="For whole-plant or field photos. Slower." />
                  <Switch checked={opts.heatmaps} onChange={(v) => setOpts({ ...opts, heatmaps: v })} label="Make heatmaps" hint="Adds Grad-CAM images to the ZIP and PDF cards. Roughly doubles the time." />
                  <Switch checked={opts.yr19} onChange={(v) => setOpts({ ...opts, yr19: v })} label="YellowRust19 category" hint="Photos are not rotated for this model." />
                </div>
                <Button size="lg" disabled={files.length > max} onClick={start}>Score {files.length} photo{files.length > 1 ? "s" : ""}</Button>
              </div>
            </Card>
          )}
        </>
      )}

      {job && !job.finished && (
        <Card className="px-6 py-8">
          <div className="mb-2 flex justify-between text-sm"><span>Scoring {Math.min(job.done + 1, job.total)} of {job.total}{job.current ? `: ${job.current}` : ""}</span>
            <span className="tabular-nums">{Math.round((job.done / job.total) * 100)}%</span></div>
          <div className="h-3 overflow-hidden rounded-full bg-stone-100"><div className="h-full bg-brand-700 transition-[width]" style={{ width: `${(job.done / job.total) * 100}%` }} /></div>
        </Card>
      )}

      {job?.finished && job.error && <Alert tone="error">Batch failed: {job.error}</Alert>}

      {job?.finished && !job.error && (
        <>
          <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
            <Stat label="Photos" value={rows.length} hint={`${job.seconds.toFixed(0)} s in total`} />
            {Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([k, v]) => <Stat key={k} label={k} value={v} tone={k === "Error" ? "bad" : undefined} />)}
          </div>
          <Card>
            <div className="flex flex-col gap-3 border-b border-stone-100 px-5 py-4 lg:flex-row lg:items-center">
              <div className="flex flex-wrap gap-1.5">
                {["All", ...Object.keys(counts)].map((k) => (
                  <button key={k} onClick={() => setFilter(k)} className={`rounded-full px-3 py-1 text-xs font-medium ring-1 ${filter === k ? "bg-brand-800 text-white ring-brand-800" : "bg-white text-stone-700 ring-stone-300"}`}>
                    {k}{k !== "All" && ` (${counts[k]})`}</button>))}
              </div>
              <div className="relative lg:ml-auto">
                <Search className="absolute left-2.5 top-2.5 size-4 text-stone-400" />
                <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search file name"
                  className="h-9 w-full rounded-lg border border-stone-300 pl-8 pr-3 text-sm outline-none focus:border-brand-600 lg:w-56" />
              </div>
              <div className="flex gap-2">
                <a href={api.batchCsvUrl(job.id)} download><Button size="sm" variant="outline"><Download className="size-4" />CSV</Button></a>
                <Button size="sm" variant="outline" loading={zipBusy} onClick={downloadZip}><FileArchive className="size-4" />ZIP with PDF cards</Button>
                <Button size="sm" variant="ghost" onClick={clear}><Trash2 className="size-4" />Clear</Button>
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-stone-50 text-left text-xs uppercase tracking-wide text-stone-500">
                  <tr><th className="px-4 py-2.5">Photo</th><th className="px-4 py-2.5">Result</th><th className="px-4 py-2.5 text-right">Score</th>
                    {rows.some((r) => r.scan_estimate !== undefined) && <th className="px-4 py-2.5">Leaf scan</th>}
                    {rows.some((r) => r.yr19_top !== undefined) && <th className="px-4 py-2.5">YellowRust19</th>}
                    <th className="px-4 py-2.5">Photo check</th></tr>
                </thead>
                <tbody className="divide-y divide-stone-100">
                  {shown.map((r, i) => (
                    <tr key={i} className="hover:bg-stone-50/60">
                      <td className="px-4 py-2"><div className="flex items-center gap-3">
                        {r.thumb ? <img src={r.thumb} alt="" className="size-10 rounded object-cover ring-1 ring-stone-200" /> : <div className="size-10 rounded bg-stone-100" />}
                        <span className="max-w-[16rem] truncate">{r.image}</span></div></td>
                      <td className="px-4 py-2"><Badge tone={tone(r.status_label)}>{r.status_label}</Badge>
                        {r.error && <div className="mt-1 text-xs text-red-700">{r.error}</div>}</td>
                      <td className="px-4 py-2 text-right tabular-nums">{(() => { const v = hasCautious ? r.cautious_confidence : r.confidence; return typeof v === "number" ? v.toFixed(3) : ""; })()}</td>
                      {r.scan_estimate !== undefined && <td className="px-4 py-2">{String(r.scan_estimate)}{r.scan_changed === true && <Badge tone="amber" className="ml-1.5">changed</Badge>}</td>}
                      {r.yr19_top !== undefined && <td className="px-4 py-2">{String(r.yr19_top)}</td>}
                      <td className="px-4 py-2 text-xs text-stone-600">{r.quality_ok === true ? "OK" : String(r.quality_warnings ?? "")}</td>
                    </tr>))}
                </tbody>
              </table>
            </div>
          </Card>
          <p className="text-xs text-stone-500">Results stay in the app's memory until you press Clear or score another batch. Scores are estimates, not a diagnosis.</p>
        </>
      )}
    </div>
  );
}
