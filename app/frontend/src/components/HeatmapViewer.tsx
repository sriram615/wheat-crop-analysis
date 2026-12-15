import { useEffect, useState } from "react";
import { api } from "../lib/api";
import type { Score } from "../lib/types";
import { Spinner } from "./ui";
import { cn } from "../lib/cn";

/** Model input beside its Grad-CAM, with a class picker. Fetches other classes on demand. */
export function HeatmapViewer({ id, model, scores, defaultClass, preview, heatmap, grid, input, wide = false }: {
  id: string; model: "four" | "yr19"; scores: Score[]; defaultClass: string; preview: string | null;
  heatmap: string | null; grid: string; input: string; wide?: boolean }) {
  const [cls, setCls] = useState(defaultClass);
  const [img, setImg] = useState<string | null>(heatmap);
  const [busy, setBusy] = useState(false);

  useEffect(() => { setCls(defaultClass); setImg(heatmap); }, [id, defaultClass, heatmap]);

  const pick = async (c: string) => {
    setCls(c);
    if (c === defaultClass && heatmap) { setImg(heatmap); return; }
    setBusy(true);
    try { setImg((await api.heatmap(id, model, c)).heatmap); } finally { setBusy(false); }
  };

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-1.5">
        {scores.map((s) => (
          <button key={s.name} onClick={() => pick(s.name)}
            className={cn("rounded-full px-3 py-1 text-xs font-medium ring-1",
              cls === s.name ? "bg-brand-800 text-white ring-brand-800" : "bg-white text-stone-700 ring-stone-300 hover:ring-stone-400")}>
            {s.display}</button>
        ))}
      </div>
      <div className={cn("grid gap-3", wide ? "grid-cols-1" : "grid-cols-2 max-w-xl")}>
        <figure>
          {preview && <img src={preview} alt="Model input" className="w-full rounded-lg ring-1 ring-stone-200" />}
          <figcaption className="mt-1 text-xs text-stone-500">What the model sees ({input})</figcaption>
        </figure>
        <figure className="relative">
          {img ? <img src={img} alt="Grad-CAM" className={cn("w-full rounded-lg ring-1 ring-stone-200", busy && "opacity-40")} />
            : <div className="flex aspect-square items-center justify-center rounded-lg bg-stone-100 text-xs text-stone-500">Turn on heatmaps in Options</div>}
          {busy && <div className="absolute inset-0 flex items-center justify-center"><Spinner /></div>}
          <figcaption className="mt-1 text-xs text-stone-500">Grad-CAM, red = most influence</figcaption>
        </figure>
      </div>
      <p className="text-xs leading-relaxed text-stone-500">
        Grad-CAM highlights the parts of the image that most raised the score for the chosen class. It is a coarse
        visual aid (a {grid} grid stretched over the image), not a map of lesions, and it has not been checked
        against expert annotations. Grey bars are padding added to keep the leaf's shape.
      </p>
    </div>
  );
}
