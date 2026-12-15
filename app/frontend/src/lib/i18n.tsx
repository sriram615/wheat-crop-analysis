// Language state for the whole app. Strings come from two places:
//  - the backend table (wheat_app/i18n.py): advice, second opinion, chat, class names
//  - UI (ui-strings.ts): button and menu words only used by the React screens
import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { api } from "./api";
import type { Lang } from "./types";
import { UI } from "./ui-strings";

type Table = Record<string, Record<string, string>>;
interface Ctx {
  lang: Lang;
  setLang: (l: Lang) => void;
  langs: Record<string, string>;
  /** Backend string (wheat_app/i18n.py) or React UI string, with {placeholders}. */
  t: (key: string, fmt?: Record<string, string | number>) => string;
  cls: (label: string) => string;
}

const LangCtx = createContext<Ctx | null>(null);
const STORE = "wheat.lang";

function fill(s: string, fmt?: Record<string, string | number>) {
  return fmt ? s.replace(/\{(\w+)(?::[^}]*)?\}/g, (m, k) => (k in fmt ? String(fmt[k]) : m)) : s;
}

export function LangProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(() => (localStorage.getItem(STORE) as Lang) || "en");
  const [strings, setStrings] = useState<Table>({});
  const [classes, setClasses] = useState<Table>({});
  const [langs, setLangs] = useState<Record<string, string>>({ en: "English" });

  useEffect(() => {
    api.i18n().then((d) => { setStrings(d.strings); setClasses(d.classes); setLangs(d.langs); }).catch(() => {});
  }, []);
  useEffect(() => { document.documentElement.lang = lang; }, [lang]);

  const value = useMemo<Ctx>(() => ({
    lang,
    langs,
    setLang: (l) => { localStorage.setItem(STORE, l); setLangState(l); },
    t: (key, fmt) => {
      const row = strings[key] ?? (UI[key] as Record<string, string> | undefined);
      if (!row) return key;
      return fill(row[lang] ?? row.en ?? key, fmt);
    },
    cls: (label) => classes[label]?.[lang] ?? classes[label]?.en ?? label,
  }), [lang, langs, strings, classes]);

  return <LangCtx.Provider value={value}>{children}</LangCtx.Provider>;
}

export function useLang() {
  const c = useContext(LangCtx);
  if (!c) throw new Error("useLang outside LangProvider");
  return c;
}
