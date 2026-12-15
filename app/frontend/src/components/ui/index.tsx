// Small set of shadcn-style building blocks. Every screen uses these, so the look stays consistent.
import { useState, type ButtonHTMLAttributes, type HTMLAttributes, type ReactNode } from "react";
import { ChevronDown, Loader2 } from "lucide-react";
import { cn } from "../../lib/cn";

type Variant = "primary" | "secondary" | "ghost" | "outline" | "danger";
const variants: Record<Variant, string> = {
  primary: "bg-brand-800 text-white hover:bg-brand-900 shadow-sm",
  secondary: "bg-stone-100 text-stone-900 hover:bg-stone-200",
  outline: "border border-stone-300 bg-white text-stone-800 hover:bg-stone-50",
  ghost: "text-stone-700 hover:bg-stone-100",
  danger: "bg-red-700 text-white hover:bg-red-800",
};
const sizes = { sm: "h-8 px-3 text-sm", md: "h-10 px-4 text-sm", lg: "h-14 px-6 text-base", xl: "h-16 px-7 text-lg" };

export function Button({ variant = "primary", size = "md", loading, className, children, ...p }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; size?: keyof typeof sizes; loading?: boolean }) {
  return (
    <button
      className={cn("inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-colors",
        "disabled:opacity-50 disabled:pointer-events-none select-none", variants[variant], sizes[size], className)}
      disabled={loading || p.disabled} {...p}>
      {loading && <Loader2 className="size-4 animate-spin" />}
      {children}
    </button>
  );
}

export function Card({ className, ...p }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("rounded-xl border border-stone-200 bg-white shadow-[0_1px_2px_rgba(0,0,0,0.04)]", className)} {...p} />;
}

export function CardHeader({ title, sub, icon, right }: { title: ReactNode; sub?: ReactNode; icon?: ReactNode; right?: ReactNode }) {
  return (
    <div className="flex items-start gap-3 border-b border-stone-100 px-5 py-4">
      {icon && <div className="mt-0.5 text-brand-700">{icon}</div>}
      <div className="min-w-0 flex-1">
        <h3 className="text-[15px] font-semibold leading-tight text-stone-900">{title}</h3>
        {sub && <p className="mt-1 text-sm text-stone-500">{sub}</p>}
      </div>
      {right}
    </div>
  );
}

export function Badge({ tone = "stone", className, ...p }: HTMLAttributes<HTMLSpanElement> & {
  tone?: "stone" | "green" | "amber" | "red" | "blue" }) {
  const tones = {
    stone: "bg-stone-100 text-stone-700 ring-stone-200",
    green: "bg-brand-50 text-brand-800 ring-brand-200",
    amber: "bg-amber-50 text-amber-800 ring-amber-200",
    red: "bg-red-50 text-red-800 ring-red-200",
    blue: "bg-sky-50 text-sky-800 ring-sky-200",
  };
  return <span className={cn("inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset", tones[tone], className)} {...p} />;
}

export function Alert({ tone = "info", icon, children, className }: {
  tone?: "info" | "warn" | "error" | "success"; icon?: ReactNode; children: ReactNode; className?: string }) {
  const tones = {
    info: "bg-sky-50 border-sky-200 text-sky-900",
    warn: "bg-amber-50 border-amber-200 text-amber-900",
    error: "bg-red-50 border-red-200 text-red-900",
    success: "bg-brand-50 border-brand-200 text-brand-900",
  };
  return (
    <div className={cn("flex gap-3 rounded-lg border px-4 py-3 text-sm leading-relaxed", tones[tone], className)}>
      {icon && <div className="mt-0.5 shrink-0">{icon}</div>}
      <div className="min-w-0">{children}</div>
    </div>
  );
}

export function Switch({ checked, onChange, label, hint, disabled }: {
  checked: boolean; onChange: (v: boolean) => void; label: ReactNode; hint?: ReactNode; disabled?: boolean }) {
  return (
    <label className={cn("flex cursor-pointer items-start gap-3", disabled && "opacity-50 cursor-not-allowed")}>
      <button type="button" role="switch" aria-checked={checked} disabled={disabled} onClick={() => onChange(!checked)}
        className={cn("relative mt-0.5 inline-flex h-5 w-9 shrink-0 rounded-full transition-colors",
          checked ? "bg-brand-700" : "bg-stone-300")}>
        <span className={cn("absolute top-0.5 size-4 rounded-full bg-white shadow transition-transform",
          checked ? "translate-x-4.5" : "translate-x-0.5")} />
      </button>
      <span className="min-w-0">
        <span className="block text-sm font-medium text-stone-800">{label}</span>
        {hint && <span className="mt-0.5 block text-xs text-stone-500">{hint}</span>}
      </span>
    </label>
  );
}

export function Collapsible({ title, sub, defaultOpen = false, children, className, icon }: {
  title: ReactNode; sub?: ReactNode; defaultOpen?: boolean; children: ReactNode; className?: string; icon?: ReactNode }) {
  const [open, setOpen] = useState(defaultOpen);
  return (
    <Card className={className}>
      <button type="button" onClick={() => setOpen(!open)} aria-expanded={open}
        className="flex w-full items-center gap-3 px-5 py-4 text-left">
        {icon && <span className="text-stone-500">{icon}</span>}
        <span className="min-w-0 flex-1">
          <span className="block text-[15px] font-semibold text-stone-900">{title}</span>
          {sub && <span className="mt-0.5 block text-sm text-stone-500">{sub}</span>}
        </span>
        <ChevronDown className={cn("size-5 text-stone-400 transition-transform", open && "rotate-180")} />
      </button>
      {open && <div className="border-t border-stone-100 px-5 py-5">{children}</div>}
    </Card>
  );
}

export function Tabs<T extends string>({ value, onChange, items }: {
  value: T; onChange: (v: T) => void; items: { value: T; label: ReactNode }[] }) {
  return (
    <div className="inline-flex flex-wrap gap-1 rounded-lg bg-stone-100 p-1">
      {items.map((it) => (
        <button key={it.value} type="button" onClick={() => onChange(it.value)}
          className={cn("rounded-md px-3 py-1.5 text-sm font-medium transition-colors",
            value === it.value ? "bg-white text-stone-900 shadow-sm" : "text-stone-600 hover:text-stone-900")}>
          {it.label}
        </button>
      ))}
    </div>
  );
}

export function Spinner({ className }: { className?: string }) {
  return <Loader2 className={cn("size-5 animate-spin text-brand-700", className)} />;
}

export function Stat({ label, value, hint, tone }: { label: ReactNode; value: ReactNode; hint?: ReactNode; tone?: "good" | "bad" }) {
  return (
    <Card className="px-5 py-4">
      <div className="text-xs font-medium uppercase tracking-wide text-stone-500">{label}</div>
      <div className={cn("mt-1.5 text-2xl font-semibold tabular-nums", tone === "bad" ? "text-red-700" : "text-stone-900")}>{value}</div>
      {hint && <div className="mt-1 text-xs text-stone-500">{hint}</div>}
    </Card>
  );
}
