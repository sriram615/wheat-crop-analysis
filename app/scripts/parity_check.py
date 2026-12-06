"""Compare app scores with the notebook's saved predictions for the same image files.

    python scripts/parity_check.py --images DIR --csv predictions_v2_<set>.csv [--name-col name] \
        [--yr19-samples DIR --yr19-csv test_predictions.csv] --out docs/parity_results.csv

Four-class: each file under --images whose name matches a row of the NB07 predictions CSV(s)
(--csv, comma-separated; column --name-col, matched by dataset path with "__" for "/", or by file name) is scored with the app pipeline and compared
with the notebook's calibrated prob_* columns. YellowRust19 (optional): files named by
their dataset path with "/" replaced by "__", compared with NB04's test_predictions.csv.
Read-only check; never use it to change models or thresholds.
"""
import argparse
import glob
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd  # noqa: E402
from wheat_app.config import load_config, load_spec  # noqa: E402
from wheat_app.models import decide, load_model, predict  # noqa: E402
from wheat_app.preprocessing import load_upload, model_input  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--images", required=True); ap.add_argument("--csv", required=True)
ap.add_argument("--name-col", default="name")
ap.add_argument("--yr19-samples"); ap.add_argument("--yr19-csv")
ap.add_argument("--out", default="parity_results.csv")
a = ap.parse_args()
spec, cfg = load_spec(), load_config()
four = load_model("four_class", spec, cfg.four_class_checkpoint, cfg.four_class_sha256)
print(f"four-class: {four.run_id} sha {four.sha256[:12]} T={four.temperature} pipeline={four.pipeline}")
nb = pd.concat([pd.read_csv(c) for c in a.csv.split(",")], ignore_index=True)
by_path = nb.set_index(nb[a.name_col].astype(str))
by_base = nb.set_index(nb[a.name_col].astype(str).map(os.path.basename))
rows = []
for f in sorted(glob.glob(os.path.join(a.images, "**", "*"), recursive=True)):
    base = os.path.basename(f)
    rel = base.replace("__", "/")  # sample files are named by dataset path with "/" -> "__"
    if rel in by_path.index:
        r = by_path.loc[rel]
    elif base in by_base.index and by_base.index.tolist().count(base) == 1:
        r = by_base.loc[base]
    else:
        continue
    img = load_upload(Path(f).read_bytes(), 50 << 20)
    p = predict(four, model_input(img, four.width, four.height, four.exif_transpose, four.pipeline)[0])
    d = decide(p, four.class_names, four.low_confidence_threshold)
    ref = [float(r[f"prob_{c}"]) for c in four.class_names]
    rows.append(dict(model="four_class_v2", image=base, fmt=img.format, actual=r.get("label", ""), nb_pred=r["predicted"],
                     app_pred=d["label"], nb_conf=round(max(ref), 4), app_conf=round(d["top_score"], 4),
                     max_abs_diff=max(abs(x - y) for x, y in zip(p, ref))))
if a.yr19_samples and a.yr19_csv:
    yr = load_model("yr19_severity", spec, cfg.yr19_checkpoint, spec["models"]["yr19_severity"]["checkpoint_sha256"])
    y = pd.read_csv(a.yr19_csv).set_index("relative_path")
    for f in sorted(glob.glob(os.path.join(a.yr19_samples, "*"))):
        rel = os.path.basename(f).replace("__", "/"); r = y.loc[rel]
        img = load_upload(Path(f).read_bytes(), 50 << 20)
        p = predict(yr, model_input(img, yr.width, yr.height, yr.exif_transpose, yr.pipeline)[0])
        ref = [r[f"prob_{c}"] for c in yr.class_names]
        rows.append(dict(model="yr19", image=rel, fmt=img.format, actual=r.actual, nb_pred=r.predicted,
                         app_pred=yr.class_names[max(range(6), key=p.__getitem__)], nb_conf=round(max(ref), 4),
                         app_conf=round(max(p), 4), max_abs_diff=max(abs(x - y) for x, y in zip(p, ref))))
df = pd.DataFrame(rows)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 20)
print(df.to_string(index=False))
df.to_csv(a.out, index=False)
print(f"{len(df)} images | ALL PREDICTIONS MATCH: {(df.nb_pred == df.app_pred).all()} | "
      f"max abs diff {df.max_abs_diff.max():.5f} | median {df.max_abs_diff.median():.5f}")
