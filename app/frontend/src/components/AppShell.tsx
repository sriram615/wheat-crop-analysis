import { NavLink, Outlet } from "react-router-dom";
import { BarChart3, Info, Images, Leaf, Languages } from "lucide-react";
import { useLang } from "../lib/i18n";
import type { Lang } from "../lib/types";
import { cn } from "../lib/cn";

const NAV = [
  { to: "/", key: "nav_check", icon: Leaf, end: true },
  { to: "/batch", key: "nav_batch", icon: Images },
  { to: "/research", key: "nav_research", icon: BarChart3 },
  { to: "/about", key: "nav_about", icon: Info },
];

export function LanguagePicker({ big = false }: { big?: boolean }) {
  const { lang, setLang, langs } = useLang();
  return (
    <div className={cn("inline-flex items-center gap-1 rounded-lg bg-stone-100 p-1", big && "p-1.5")} role="radiogroup" aria-label="Language">
      <Languages className="mx-1.5 size-4 text-stone-500" aria-hidden />
      {Object.entries(langs).map(([code, name]) => (
        <button key={code} role="radio" aria-checked={lang === code} onClick={() => setLang(code as Lang)}
          className={cn("rounded-md px-2.5 py-1 text-sm font-medium transition-colors",
            big && "px-3.5 py-2 text-base",
            lang === code ? "bg-white text-brand-900 shadow-sm" : "text-stone-600 hover:text-stone-900")}>
          {name.split(" (")[0]}
        </button>
      ))}
    </div>
  );
}

export function AppShell() {
  const { t } = useLang();
  return (
    <div className="min-h-dvh pb-20 md:pb-0">
      <header className="sticky top-0 z-30 border-b border-stone-200 bg-white/85 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-6xl items-center gap-4 px-4">
          <NavLink to="/" className="flex items-center gap-2.5">
            <img src="/favicon.svg" alt="" className="size-7" />
            <span className="hidden font-semibold tracking-tight text-stone-900 sm:inline">Wheat Crop Analysis</span>
          </NavLink>
          <nav className="ml-4 hidden items-center gap-1 md:flex">
            {NAV.map(({ to, key, icon: Icon, end }) => (
              <NavLink key={to} to={to} end={end}
                className={({ isActive }) => cn("flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium",
                  isActive ? "bg-brand-50 text-brand-900" : "text-stone-600 hover:bg-stone-100 hover:text-stone-900")}>
                <Icon className="size-4" />{t(key)}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto"><LanguagePicker /></div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6 md:py-8"><Outlet /></main>

      <footer className="mx-auto max-w-6xl px-4 pb-8 text-xs text-stone-500">
        University research prototype, not a diagnosis. Confirm any disease with your KVK or an agronomist.
      </footer>

      {/* Phone: bottom tab bar */}
      <nav className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-4 border-t border-stone-200 bg-white pb-[env(safe-area-inset-bottom)] md:hidden">
        {NAV.map(({ to, key, icon: Icon, end }) => (
          <NavLink key={to} to={to} end={end}
            className={({ isActive }) => cn("flex flex-col items-center gap-0.5 py-2 text-[11px] font-medium",
              isActive ? "text-brand-800" : "text-stone-500")}>
            <Icon className="size-5" /><span className="line-clamp-1 px-1 text-center">{t(key)}</span>
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
