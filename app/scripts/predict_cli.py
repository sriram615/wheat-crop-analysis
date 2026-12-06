"""Score image files from the command line.

    python scripts/predict_cli.py leaf1.jpg leaf2.png [--yr19] [--csv out.csv]

Four-class scores are the calibrated v2 scores (softmax of logits / temperature), the same
numbers the app shows. Expect differences from the notebook CSVs in the third decimal place
or smaller (the notebook used fp16 on GPU, this runs fp32 on CPU).
"""
import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from wheat_app.config import load_config, load_spec  # noqa: E402
from wheat_app.models import decide, load_model, predict  # noqa: E402
from wheat_app.preprocessing import load_upload, model_input  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("images", nargs="+")
    ap.add_argument("--yr19", action="store_true", help="also run the YellowRust19 six-class model")
    ap.add_argument("--csv", help="write results to this CSV file")
    args = ap.parse_args()
    spec, cfg = load_spec(), load_config()
    four = load_model("four_class", spec, cfg.four_class_checkpoint, cfg.four_class_sha256)
    yr = load_model("yr19_severity", spec, cfg.yr19_checkpoint, spec["models"]["yr19_severity"]["checkpoint_sha256"]) if args.yr19 else None

    rows = []
    for path in args.images:
        img = load_upload(Path(path).read_bytes(), cfg.max_upload_mb * 1024 * 1024)
        p4 = predict(four, model_input(img, four.width, four.height, four.exif_transpose, four.pipeline)[0])
        d = decide(p4, four.class_names, four.low_confidence_threshold)
        row = {"image": path, "predicted": d["label"], "not_sure": d["not_sure"], "confidence": round(d["top_score"], 6)}
        row.update({f"prob_{n}": round(v, 6) for n, v in zip(four.class_names, p4)})
        if yr:
            p6 = predict(yr, model_input(img, yr.width, yr.height, yr.exif_transpose, yr.pipeline)[0])
            row["yr19_argmax"] = yr.class_names[max(range(6), key=p6.__getitem__)]
            row.update({f"yr19_prob_{n}": round(v, 6) for n, v in zip(yr.class_names, p6)})
        rows.append(row)
        print(row)
    if args.csv:
        with open(args.csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()
