import type { Score } from "../lib/types";
import { styleFor } from "../lib/classes";
import { cn } from "../lib/cn";

/** Horizontal score bars, highest first. */
export function ScoreBars({ scores, highlight, colorBy = "class" }: {
  scores: Score[]; highlight?: string; colorBy?: "class" | "brand" }) {
  const sorted = [...scores].sort((a, b) => b.score - a.score);
  return (
    <div className="space-y-2.5">
      {sorted.map((s) => {
        const color = colorBy === "class" ? styleFor(s.name).color : "#166534";
        return (
          <div key={s.name}>
            <div className="mb-1 flex justify-between gap-3 text-sm">
              <span className={cn("truncate", s.name === highlight ? "font-semibold text-stone-900" : "text-stone-600")}>{s.display}</span>
              <span className="tabular-nums text-stone-700">{s.score.toFixed(3)}</span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-stone-100">
              <div className="h-full rounded-full transition-[width] duration-500" style={{ width: `${Math.max(0.5, s.score * 100)}%`, background: color, opacity: s.name === highlight ? 1 : 0.55 }} />
            </div>
          </div>
        );
      })}
    </div>
  );
}
