import { useEffect, useRef, useState } from "react";
import Markdown from "react-markdown";
import { MessageCircle, SendHorizonal, User } from "lucide-react";
import { api } from "../lib/api";
import { useLang } from "../lib/i18n";
import { Alert, Button, Card, CardHeader } from "./ui";
import { cn } from "../lib/cn";

type Msg = { role: "user" | "assistant"; content: string };

const SUGGEST: Record<string, string[]> = {
  en: ["How sure is this?", "What should I do next?", "What does this disease look like?"],
  hi: ["यह कितना पक्का है?", "अब मुझे क्या करना चाहिए?", "यह बीमारी कैसी दिखती है?"],
  pa: ["ਇਹ ਕਿੰਨਾ ਪੱਕਾ ਹੈ?", "ਹੁਣ ਮੈਨੂੰ ਕੀ ਕਰਨਾ ਚਾਹੀਦਾ ਹੈ?", "ਇਹ ਬਿਮਾਰੀ ਕਿਹੋ ਜਿਹੀ ਦਿਸਦੀ ਹੈ?"],
};

/** "Ask about this result": text-only chat (the photo is never sent here). */
export function ChatPanel({ id, available, model, resetKey }: { id: string; available: boolean; model: string; resetKey: string }) {
  const { t, lang } = useLang();
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [q, setQ] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [ctx, setCtx] = useState<string | null>(null);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => { setMsgs([]); setErr(null); setCtx(null); }, [resetKey, lang]);
  useEffect(() => { end.current?.scrollIntoView({ block: "nearest", behavior: "smooth" }); }, [msgs]);

  const send = async (text: string) => {
    const question = text.trim().slice(0, 2000);
    if (!question || busy) return;
    const history: Msg[] = [...msgs, { role: "user", content: question }];
    setMsgs([...history, { role: "assistant", content: "" }]);
    setQ(""); setBusy(true); setErr(null);
    try {
      const full = await api.chat(id, lang, history, (s) =>
        setMsgs([...history, { role: "assistant", content: s }]));
      if (!full) throw new Error("No answer");
    } catch (e) {
      setErr((e as Error).message); setMsgs(msgs);
    } finally { setBusy(false); }
  };

  return (
    <Card>
      <CardHeader icon={<MessageCircle className="size-5" />} title={t("chat_title")}
        sub={available ? `Answers from ${model} on Groq. Only a text summary of this result is sent, never the photo. Answers can be wrong.` : undefined} />
      <div className="px-5 py-5">
        {!available ? <Alert tone="info">{t("chat_off")}</Alert> : (
          <>
            <div className="max-h-[28rem] space-y-4 overflow-y-auto">
              {msgs.map((m, i) => (
                <div key={i} className={cn("flex gap-3", m.role === "user" && "flex-row-reverse")}>
                  <div className={cn("flex size-8 shrink-0 items-center justify-center rounded-full",
                    m.role === "user" ? "bg-stone-200 text-stone-700" : "bg-brand-800 text-white")}>
                    {m.role === "user" ? <User className="size-4" /> : <MessageCircle className="size-4" />}
                  </div>
                  <div className={cn("prose-sm max-w-[85%] rounded-2xl px-4 py-2.5 text-[15px] leading-relaxed",
                    m.role === "user" ? "bg-stone-100" : "bg-white ring-1 ring-stone-200")}>
                    {m.content ? <Markdown>{m.content}</Markdown> : <span className="animate-pulse text-stone-400">…</span>}
                  </div>
                </div>
              ))}
              <div ref={end} />
            </div>
            {msgs.length === 0 && (
              <div className="flex flex-wrap gap-2">
                {(SUGGEST[lang] ?? SUGGEST.en).map((s) => (
                  <button key={s} onClick={() => send(s)}
                    className="rounded-full border border-stone-300 bg-white px-3.5 py-1.5 text-sm text-stone-700 hover:border-brand-600 hover:text-brand-800">{s}</button>
                ))}
              </div>
            )}
            {err && <Alert tone="error" className="mt-3">{err}</Alert>}
            <form className="mt-4 flex gap-2" onSubmit={(e) => { e.preventDefault(); send(q); }}>
              <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("chat_placeholder")} maxLength={2000}
                className="h-12 min-w-0 flex-1 rounded-lg border border-stone-300 bg-white px-4 text-[15px] outline-none focus:border-brand-600 focus:ring-2 focus:ring-brand-100" />
              <Button type="submit" size="lg" loading={busy} disabled={!q.trim()} aria-label={t("send")}>
                <SendHorizonal className="size-5" /><span className="hidden sm:inline">{t("send")}</span></Button>
            </form>
            <details className="mt-3 text-xs text-stone-500" onToggle={(e) => {
              if ((e.target as HTMLDetailsElement).open && ctx === null) api.chatContext(id).then((c) => setCtx(c.context)).catch(() => {});
            }}>
              <summary className="cursor-pointer">{t("show_what_sent")}</summary>
              <pre className="mt-2 whitespace-pre-wrap rounded-lg bg-stone-50 p-3 font-mono text-[11px] text-stone-700">{ctx ?? "…"}</pre>
            </details>
          </>
        )}
      </div>
    </Card>
  );
}
