import { useEffect, useState } from "react";
import { Bot, Eye, ScanEye } from "lucide-react";
import { api } from "../lib/api";
import { useLang } from "../lib/i18n";
import type { Analysis, SecondOpinion as SO } from "../lib/types";
import { Alert, Button, Card, CardHeader } from "./ui";

/** Optional AI vision second opinion. Sends a small copy of the photo, so only on a tap. */
export function SecondOpinion({ r, available, onDone }: { r: Analysis; available: boolean; onDone: (so: SO) => void }) {
  const { t, cls, lang } = useLang();
  const [so, setSo] = useState<SO | null>(r.second_opinion ?? null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [info, setInfo] = useState<{ kb: number; model: string } | null>(null);

  useEffect(() => { setSo(r.second_opinion ?? null); setErr(null); }, [r.id, r.second_opinion]);
  useEffect(() => { if (available) api.visionPreview(r.id).then(setInfo).catch(() => {}); }, [r.id, available]);

  const ask = async () => {
    setBusy(true); setErr(null);
    try { const o = await api.vision(r.id, lang); setSo(o); onDone(o); }
    catch (e) { setErr(t("so_offline", { err: (e as Error).message })); }
    finally { setBusy(false); }
  };

  const four = r.four!;
  const appSays = four.state === "answered" ? cls(r.final_label ?? four.label) : t(four.state === "unfamiliar" ? "unfamiliar" : "not_sure");
  const tone = so ? ({ agree: "success", disagree: "warn", unclear: "info" } as const)[so.verdict] : "info";

  return (
    <Card>
      <CardHeader icon={<ScanEye className="size-5" />} title={t("so_title")} sub={t("so_explain")} />
      <div className="space-y-4 px-5 py-5">
        {!available && <Alert tone="info">{t("so_no_key")}</Alert>}
        {available && !so && (
          <div className="space-y-3">
            {info && <p className="text-xs text-stone-500">{t("so_privacy", { kb: info.kb, model: info.model })}</p>}
            <Button size="lg" variant="outline" onClick={ask} loading={busy}><Eye className="size-5" />
              {busy ? t("so_waiting") : t("so_button")}</Button>
          </div>
        )}
        {err && <Alert tone="warn">{err}</Alert>}
        {so && (
          <>
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="rounded-lg bg-stone-50 p-4 ring-1 ring-stone-200">
                <div className="text-xs font-medium uppercase tracking-wide text-stone-500">{t("so_app")}</div>
                <div className="mt-1 text-xl font-semibold">{appSays}</div>
              </div>
              <div className="rounded-lg bg-stone-50 p-4 ring-1 ring-stone-200">
                <div className="flex items-center gap-1.5 text-xs font-medium uppercase tracking-wide text-stone-500"><Bot className="size-3.5" />{t("so_ai")}</div>
                <div className="mt-1 text-xl font-semibold">{so.local}</div>
                <div className="mt-1 text-sm text-stone-600">{t("so_confidence", { c: t(`conf_${so.confidence}`) })}</div>
                {so.other_name && <div className="text-sm text-stone-600">{t("so_other_name", { n: so.other_name })}</div>}
              </div>
            </div>
            {so.what_i_see && <p className="text-[15px] text-stone-700"><b>{t("so_sees")}:</b> {so.what_i_see}</p>}
            <Alert tone={tone}>{t(so.verdict)}</Alert>
            <p className="text-xs text-stone-500">Model: {so.model}. The app's own result above is not changed by this.</p>
          </>
        )}
      </div>
    </Card>
  );
}
