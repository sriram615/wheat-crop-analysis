// The farmer screen: language, photo, one big result, what to do. Extras live under "Advanced details".
import { useCallback, useEffect, useRef, useState } from "react";
import { useLocation } from "react-router-dom";
import { Download, FlaskConical, RefreshCcw, SlidersHorizontal } from "lucide-react";
import { api } from "../lib/api";
import { useLang } from "../lib/i18n";
import { useStatus } from "../lib/useStatus";
import type { Analysis, AnalyzeOptions, Sample } from "../lib/types";
import { PhotoPicker } from "../components/PhotoPicker";
import { ResultHero } from "../components/ResultHero";
import { AdviceCard } from "../components/AdviceCard";
import { SecondOpinion } from "../components/SecondOpinion";
import { ChatPanel } from "../components/ChatPanel";
import { SampleGallery } from "../components/SampleGallery";
import { AdvancedDetails, CropRotate, OptionsPanel } from "../components/Advanced";
import { Alert, Button, Card, Collapsible, Spinner, Tabs } from "../components/ui";

const DEFAULT_OPTS: AnalyzeOptions = { yr19: false, heatmaps: true, leafScan: false, rotate: 0,
  crop: { left: 0, right: 0, top: 0, bottom: 0 } };
type Source = { file?: File; sample?: string; label?: string };

export default function Check() {
  const { t, lang } = useLang();
  const { status, error: statusErr } = useStatus();
  const location = useLocation();
  const [source, setSource] = useState<Source | null>(null);
  const [opts, setOpts] = useState<AnalyzeOptions>(DEFAULT_OPTS);
  const [r, setR] = useState<Analysis | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [sampleTab, setSampleTab] = useState("kaggle_four_class");
  const top = useRef<HTMLDivElement>(null);

  const langRef = useRef(lang);
  langRef.current = lang;
  const run = useCallback(async (src: Source, o: AnalyzeOptions) => {
    setBusy(true); setErr(null);
    try { setR(await api.analyze(src, o, langRef.current)); }
    catch (e) { setErr((e as Error).message); setR(null); }
    finally { setBusy(false); }
  }, []);

  // Re-score when the photo or options change.
  useEffect(() => { if (source) run(source, opts); }, [source, opts, run]);

  // A language change only needs the advice text again, not a new score.
  const rid = r?.id, finalLabel = r?.final_label ?? null;
  useEffect(() => {
    if (!rid) return;
    api.advice(finalLabel, lang).then((a) => setR((cur) => (cur && cur.id === rid ? { ...cur, advice: a } : cur))).catch(() => {});
  }, [lang, rid, finalLabel]);

  // A sample picked on another page arrives as router state.
  useEffect(() => {
    const s = (location.state as { sample?: Sample } | null)?.sample;
    if (s) pickSample(s);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [location.state]);

  const pickFile = (f: File) => { setOpts({ ...DEFAULT_OPTS, yr19: opts.yr19, heatmaps: opts.heatmaps, leafScan: opts.leafScan }); setSource({ file: f }); };
  function pickSample(s: Sample) {
    setOpts({ ...DEFAULT_OPTS, heatmaps: opts.heatmaps, leafScan: opts.leafScan, yr19: opts.yr19 || s.group === "yellowrust19" });
    setSource({ sample: s.file, label: s.label });
    top.current?.scrollIntoView({ behavior: "smooth" });
  }
  const reset = () => { setSource(null); setR(null); setErr(null); window.scrollTo({ top: 0, behavior: "smooth" }); };

  return (
    <div ref={top} className="mx-auto max-w-4xl space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">{t("page_title")}</h1>
          <p className="mt-1 text-stone-600">{t("privacy_short")}</p>
        </div>
      </div>

      {statusErr && <Alert tone="error">Cannot reach the app server: {statusErr}</Alert>}
      {status && !status.four_class.loaded && <Alert tone="error">The four-class model is not available: {status.four_class.error}</Alert>}

      {!source && (
        <>
          <PhotoPicker onFile={pickFile} />
          <Collapsible title={t("try_sample")} icon={<FlaskConical className="size-5" />}
            sub="Held-out test images from the project's own splits, never used for training. Each shows its dataset label.">
            <div className="space-y-4">
              <Tabs value={sampleTab} onChange={setSampleTab} items={[
                { value: "kaggle_four_class", label: "Four-class dataset (Kaggle)" },
                { value: "yellowrust19", label: "YellowRust19 dataset" }]} />
              <SampleGallery group={sampleTab} onPick={pickSample} />
            </div>
          </Collapsible>
        </>
      )}

      {source && busy && !r && (
        <Card className="flex flex-col items-center gap-4 px-6 py-16 text-center">
          <Spinner className="size-10" />
          <div className="text-lg font-medium">{t("checking")}</div>
        </Card>
      )}

      {err && (
        <Alert tone="error">
          <b>{t("error")}:</b> {err}
          <div className="mt-3"><Button size="sm" variant="outline" onClick={reset}>{t("check_another")}</Button></div>
        </Alert>
      )}

      {r && r.four && (
        <div className={busy ? "pointer-events-none opacity-60 transition-opacity" : "transition-opacity"}>
          <div className="space-y-6">
            {source?.label && <p className="text-sm text-stone-500">Sample, dataset label: <b>{source.label}</b></p>}
            <ResultHero r={r} />

            <div className="flex flex-col gap-3 sm:flex-row">
              <Button size="lg" onClick={reset}><RefreshCcw className="size-5" />{t("check_another")}</Button>
              <a href={api.reportUrl(r.id)} download className="sm:ml-auto">
                <Button size="lg" variant="outline" className="w-full"><Download className="size-5" />{t("download_pdf")}</Button>
              </a>
            </div>

            {r.advice && <AdviceCard a={r.advice} />}

            <SecondOpinion r={r} available={!!status?.vision.available}
              onDone={(so) => setR({ ...r, second_opinion: so })} />

            <ChatPanel id={r.id} available={!!status?.chat.available} model={status?.chat.model ?? ""}
              resetKey={`${r.id}-${r.second_opinion ? 1 : 0}`} />

            <Collapsible title={t("advanced")} sub={t("advanced_sub")} icon={<SlidersHorizontal className="size-5" />}>
              <div className="space-y-8">
                <section className="space-y-3">
                  <h4 className="text-sm font-semibold">Options</h4>
                  <OptionsPanel opts={opts} setOpts={setOpts} busy={busy} />
                </section>
                <section className="space-y-3">
                  <h4 className="text-sm font-semibold">Crop or rotate the photo</h4>
                  <CropRotate opts={opts} setOpts={setOpts} id={r.id} busy={busy} />
                </section>
                <AdvancedDetails r={r} status={status} />
              </div>
            </Collapsible>
          </div>
        </div>
      )}
    </div>
  );
}
