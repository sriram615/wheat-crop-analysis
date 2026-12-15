import { useEffect, useState } from "react";
import { CheckCircle2, CircleAlert, ShieldCheck } from "lucide-react";
import { api } from "../lib/api";
import type { Dashboard } from "../lib/types";
import { useStatus } from "../lib/useStatus";
import { Badge, Card, CardHeader } from "../components/ui";

export default function About() {
  const { status } = useStatus();
  const [d, setD] = useState<Dashboard | null>(null);
  useEffect(() => { api.dashboard().then(setD); }, []);
  const Ok = ({ on }: { on: boolean }) => on ? <CheckCircle2 className="size-4 text-brand-700" /> : <CircleAlert className="size-4 text-amber-600" />;
  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <h1 className="text-2xl font-bold tracking-tight sm:text-3xl">About the model</h1>
      <Card>
        <CardHeader icon={<ShieldCheck className="size-5" />} title="Model status" />
        <ul className="divide-y divide-stone-100 text-sm">
          <li className="flex items-center gap-3 px-5 py-3"><Ok on={!!status?.four_class.loaded} />Four-class model v2
            <span className="ml-auto text-stone-500">{status?.four_class.loaded ? `${status.four_class.run_id}, epoch ${status.four_class.best_epoch}, hash verified` : status?.four_class.error}</span></li>
          <li className="flex items-center gap-3 px-5 py-3"><Ok on={!!status?.ood.on} />Unknown-photo check
            <span className="ml-auto text-right text-stone-500">{status?.ood.on ? `${status.ood.method}, T = ${status.ood.T_shift?.toFixed(2)}` : "Not installed, so every photo gets an estimate"}</span></li>
          <li className="flex items-center gap-3 px-5 py-3"><Ok on={!!status?.yr19.loaded} />YellowRust19 model
            <span className="ml-auto text-stone-500">{status?.yr19.loaded ? `${status.yr19.run_id}, hash verified` : status?.yr19.tried ? status.yr19.error : "Loads when first used"}</span></li>
          <li className="flex items-center gap-3 px-5 py-3"><Ok on={!!status?.chat.available} />Chat (Groq)
            <span className="ml-auto text-stone-500">{status?.chat.available ? status.chat.model : "Off: no GROQ_API_KEY"}</span></li>
          <li className="flex items-center gap-3 px-5 py-3"><Ok on={!!status?.vision.available} />Second opinion (Groq vision)
            <span className="ml-auto text-stone-500">{status?.vision.available ? status.vision.model : "Off"}</span></li>
        </ul>
      </Card>
      <Card>
        <CardHeader title="Four-class screen (v2)" />
        <div className="space-y-3 px-5 py-4 text-sm leading-relaxed text-stone-700">
          <p>ConvNeXt-Tiny (<code className="text-xs">{d?.four_class.run_id}</code>), classes healthy, yellow rust, Septoria, other wheat condition. Trained in
            Notebook 07 on four public sources with balanced sampling across sources. Input: EXIF rotation, resize so the long side is 320 px,
            letterbox to 320×320, ImageNet normalisation. Scores use temperature scaling (T = {d?.four_class.temperature.toFixed(3)}) fitted on
            validation data; below {d?.four_class.not_sure_below.toFixed(2)} the app says "not sure".</p>
          <p className="text-stone-500">{d?.limits}</p>
        </div>
      </Card>
      <Card>
        <CardHeader title="Honest limits" />
        <ul className="list-disc space-y-1.5 py-4 pl-10 pr-5 text-sm text-stone-700">
          <li>Not a diagnosis, and not validated in the field or across regions.</li>
          <li>Much weaker on unfamiliar photos: 0.50 to 0.76 on an unseen dataset, 0.49 on web photos.</li>
          <li>Overconfident on unfamiliar photos (web ECE {d?.web_ece.toFixed(2)}), so the "not sure" rule rarely fires.</li>
          <li>Septoria on web photos is the weakest case (1 of 9 found).</li>
          <li>Heatmaps are a coarse visual aid, not lesion maps.</li>
        </ul>
      </Card>
      <Card>
        <CardHeader title="Data and credits" />
        <ul className="divide-y divide-stone-100 text-sm">
          {d?.datasets.map((x) => (
            <li key={x.name} className="flex flex-col gap-1 px-5 py-3 sm:flex-row sm:items-center">
              <span className="font-medium">{x.name}</span><span className="text-stone-500 sm:ml-3">{x.source}</span>
              <Badge className="sm:ml-auto">{x.licence}</Badge></li>))}
        </ul>
      </Card>
      <Card>
        <CardHeader title="Privacy" />
        <p className="px-5 py-4 text-sm leading-relaxed text-stone-700">Photos are processed in memory by the computer running this app. They are not
          saved to disk, logged or sent anywhere else. Exceptions, both only when you use them: "Ask about this result" sends your questions and a
          text summary of the result (never the photo) to Groq, and "Get a second opinion" sends a smaller copy of the photo (up to 1024 px) to
          Groq's vision model.</p>
      </Card>
    </div>
  );
}
