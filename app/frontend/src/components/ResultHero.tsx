import { AlertTriangle, CheckCircle2, CircleHelp, Leaf, ScanSearch, ShieldAlert } from "lucide-react";
import type { Analysis } from "../lib/types";
import { useLang } from "../lib/i18n";
import { styleFor } from "../lib/classes";
import { Card } from "./ui";
import { cn } from "../lib/cn";

const ICONS: Record<string, typeof Leaf> = {
  healthy: CheckCircle2, yellow_rust: ShieldAlert, septoria: ShieldAlert, other_wheat_condition: AlertTriangle,
};

/** The one thing a farmer needs to read: the result, in their language, with how sure it is. */
export function ResultHero({ r }: { r: Analysis }) {
  const { t, cls, lang } = useLang();
  const four = r.four!;
  const withheld = four.state !== "answered";
  const label = withheld ? null : (r.final_label ?? four.label);
  const s = styleFor(label);
  const Icon = withheld ? CircleHelp : ICONS[label!] ?? Leaf;
  const title = withheld ? t(four.state === "unfamiliar" ? "unfamiliar" : "not_sure") : cls(label!);
  const english = !withheld && lang !== "en" ? (r.scan?.changed ? r.scan.display : four.display) : null;
  const score = r.scan?.changed ? null : four.top_score;
  const sure = score == null ? null : score >= 0.8 ? "sure_high" : score >= 0.5 ? "sure_mid" : "sure_low";

  return (
    <Card className={cn("overflow-hidden ring-1", s.ring)}>
      <div className="grid gap-0 sm:grid-cols-[220px_1fr]">
        <img src={r.image.src} alt={t("your_photo")} className="h-56 w-full object-cover sm:h-full" />
        <div className={cn("flex flex-col justify-center gap-3 p-6", s.bg)}>
          <div className="text-sm font-medium uppercase tracking-wide text-stone-500">{t("result_label")}</div>
          <div className="flex items-center gap-3">
            <Icon className="size-10 shrink-0" style={{ color: s.color }} />
            <div className="min-w-0">
              <div className={cn("text-3xl font-bold leading-tight sm:text-4xl", s.text)}>{title}</div>
              {english && <div className="text-sm text-stone-600">{english}</div>}
            </div>
          </div>
          {withheld && <p className="text-base text-stone-700">{t("retake_tip")}</p>}
          {sure && !withheld && (
            <div className="max-w-sm">
              <div className="mb-1 flex justify-between text-sm"><span className="text-stone-600">{t("how_sure")}</span>
                <span className="font-medium">{t(sure)}</span></div>
              <div className="h-2.5 overflow-hidden rounded-full bg-white ring-1 ring-stone-200">
                <div className="h-full rounded-full" style={{ width: `${Math.round(score! * 100)}%`, background: s.color }} />
              </div>
            </div>
          )}
          {r.scan?.changed && (
            <p className="flex items-center gap-2 text-sm text-stone-700"><ScanSearch className="size-4" />{t("scan_changed")}</p>
          )}
          {r.quality && !r.quality.ok && (
            <p className="flex items-start gap-2 text-sm text-amber-800">
              <AlertTriangle className="mt-0.5 size-4 shrink-0" />
              <span><b>{t("photo_problem")}:</b> {r.quality.warnings.join("; ")}</span>
            </p>
          )}
          <p className="text-xs text-stone-500">{t("short_warning")}</p>
        </div>
      </div>
    </Card>
  );
}
