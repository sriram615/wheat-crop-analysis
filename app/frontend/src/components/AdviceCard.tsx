import Markdown from "react-markdown";
import { ClipboardList, ExternalLink, Phone, Sprout } from "lucide-react";
import type { Advice } from "../lib/types";
import { useLang } from "../lib/i18n";
import { Button, Card, CardHeader } from "./ui";

/** "What to do", in the chosen language, with the Kisan Call Centre one tap away. */
export function AdviceCard({ a }: { a: Advice }) {
  const { t, cls } = useLang();
  return (
    <Card>
      <CardHeader icon={<ClipboardList className="size-5" />} title={t("what_to_do")}
        sub={a.label ? t("advice_based_on", { name: cls(a.label) }) : undefined} />
      <div className="space-y-5 px-5 py-5">
        <p className="text-base leading-relaxed text-stone-800">{a.what}</p>
        <div>
          <h4 className="mb-2 text-sm font-semibold uppercase tracking-wide text-stone-500">{t("do_now")}</h4>
          <ol className="space-y-2.5">
            {a.do.map((d, i) => (
              <li key={i} className="flex gap-3 text-base leading-relaxed">
                <span className="flex size-7 shrink-0 items-center justify-center rounded-full bg-brand-800 text-sm font-semibold text-white">{i + 1}</span>
                <span className="pt-0.5">{d}</span>
              </li>
            ))}
          </ol>
        </div>
        {a.prevent.length > 0 && (
          <div>
            <h4 className="mb-2 flex items-center gap-1.5 text-sm font-semibold uppercase tracking-wide text-stone-500">
              <Sprout className="size-4" />{t("prevent")}</h4>
            <ul className="space-y-1.5 text-[15px] text-stone-700">
              {a.prevent.map((p, i) => <li key={i} className="flex gap-2"><span className="text-brand-700">•</span>{p}</li>)}
            </ul>
          </div>
        )}
        <div className="flex flex-col gap-3 rounded-xl bg-brand-50 p-4 ring-1 ring-brand-200 sm:flex-row sm:items-center">
          <div className="prose-sm min-w-0 flex-1 text-sm text-brand-950"><Markdown>{a.helpline}</Markdown></div>
          <a href={`tel:${a.kcc_number.replace(/-/g, "")}`}>
            <Button size="lg" className="w-full whitespace-nowrap"><Phone className="size-5" />{a.kcc_number}</Button>
          </a>
        </div>
        <p className="text-xs leading-relaxed text-stone-500">
          {t("advice_note")} {t("sources")}:{" "}
          {a.sources.map((s, i) => (
            <span key={s.url}>{i > 0 && " · "}
              <a className="inline-flex items-center gap-0.5 underline hover:text-stone-800" href={s.url} target="_blank" rel="noreferrer">
                {s.name}<ExternalLink className="size-3" /></a></span>
          ))}
        </p>
      </div>
    </Card>
  );
}
