import { useEffect, useState } from "react";
import { api } from "../lib/api";
import type { Sample } from "../lib/types";
import { cn } from "../lib/cn";

/** Held-out test images from the project's own splits, labelled with their dataset label. */
export function SampleGallery({ onPick, group }: { onPick: (s: Sample) => void; group?: string }) {
  const [items, setItems] = useState<Sample[]>([]);
  useEffect(() => { api.samples().then(setItems).catch(() => {}); }, []);
  const shown = group ? items.filter((i) => i.group === group) : items;
  return (
    <div className="grid grid-cols-3 gap-3 sm:grid-cols-5">
      {shown.map((s) => {
        const wide = s.group === "yellowrust19";
        return (
          <button key={s.file} onClick={() => onPick(s)}
            className={cn("group overflow-hidden rounded-lg bg-white text-left ring-1 ring-stone-200 transition hover:ring-brand-600",
              wide && "col-span-3 sm:col-span-5 md:col-span-5")}>
            <img src={s.thumb} alt={s.label} loading="lazy" className={cn("w-full object-cover", wide ? "aspect-[7/1]" : "aspect-square")} />
            <div className="truncate px-2 py-1.5 text-xs font-medium text-stone-700 group-hover:text-brand-800">{s.label}</div>
          </button>
        );
      })}
    </div>
  );
}
