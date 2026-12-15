import { useRef, useState } from "react";
import { Camera, ImagePlus, Lightbulb } from "lucide-react";
import { Button, Card } from "./ui";
import { useLang } from "../lib/i18n";
import { cn } from "../lib/cn";

/** Big, simple photo input: camera on phones, gallery, or drag and drop on a computer. */
export function PhotoPicker({ onFile, multiple = false, onFiles }: {
  onFile?: (f: File) => void; multiple?: boolean; onFiles?: (f: File[]) => void }) {
  const { t } = useLang();
  const cam = useRef<HTMLInputElement>(null);
  const gal = useRef<HTMLInputElement>(null);
  const [drag, setDrag] = useState(false);

  const take = (list: FileList | null) => {
    if (!list || !list.length) return;
    const files = Array.from(list).filter((f) => /image\/(jpeg|png)/.test(f.type) || /\.(jpe?g|png)$/i.test(f.name));
    if (multiple) onFiles?.(files); else if (files[0]) onFile?.(files[0]);
  };

  return (
    <Card
      onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
      onDragLeave={() => setDrag(false)}
      onDrop={(e) => { e.preventDefault(); setDrag(false); take(e.dataTransfer.files); }}
      className={cn("border-2 border-dashed px-6 py-10 text-center transition-colors",
        drag ? "border-brand-600 bg-brand-50" : "border-stone-300")}>
      <div className="mx-auto mb-5 flex size-16 items-center justify-center rounded-2xl bg-brand-50 text-brand-800">
        <ImagePlus className="size-8" />
      </div>
      <div className="mx-auto flex max-w-md flex-col gap-3 sm:flex-row sm:justify-center">
        {!multiple && (
          <Button size="xl" className="w-full sm:w-auto" onClick={() => cam.current?.click()}>
            <Camera className="size-6" />{t("take_photo")}
          </Button>
        )}
        <Button size="xl" variant={multiple ? "primary" : "outline"} className="w-full sm:w-auto" onClick={() => gal.current?.click()}>
          <ImagePlus className="size-6" />{t("choose_photo")}
        </Button>
      </div>
      <p className="mt-4 hidden text-sm text-stone-500 md:block">{t("drop_here")} · JPEG / PNG</p>
      <p className="mx-auto mt-4 flex max-w-md items-start justify-center gap-2 text-sm text-stone-600">
        <Lightbulb className="mt-0.5 size-4 shrink-0 text-amber-500" />{t("photo_tips")}
      </p>
      <input ref={cam} type="file" accept="image/jpeg,image/png" capture="environment" hidden
        onChange={(e) => { take(e.target.files); e.target.value = ""; }} />
      <input ref={gal} type="file" accept="image/jpeg,image/png" multiple={multiple} hidden
        onChange={(e) => { take(e.target.files); e.target.value = ""; }} />
    </Card>
  );
}
