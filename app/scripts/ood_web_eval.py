"""Evaluate the unknown-photo check and cautious scores on the 35 web photos (read once, nothing tuned).

    python scripts/ood_web_eval.py --web ../web_test

Uses web_images.csv (expected_four_class_label) and leaves out the 4 photos that are near-duplicates of
training images (yr_01, sep_01, oth_02, oth_09), as Notebook 07 did. Writes docs/OOD_WEB_EVAL.md and
docs/ood_web_eval.csv. Thresholds and temperatures come from Notebook 08 and are not changed here.
"""
import argparse
import csv
import sys
from pathlib import Path

import numpy as np

APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))
from wheat_app.config import load_config, load_spec  # noqa: E402
from wheat_app.models import load_model  # noqa: E402
from wheat_app.ood import load_ood  # noqa: E402
from wheat_app.preprocessing import load_upload  # noqa: E402
from wheat_app.scoring import score_image  # noqa: E402

NEAR_DUPLICATES = {"yr_01", "sep_01", "oth_02", "oth_09"}


def ece(conf, correct, bins=10):
    conf, correct = np.asarray(conf), np.asarray(correct, dtype=float)
    e = 0.0
    for lo in np.linspace(0, 1, bins + 1)[:-1]:
        m = (conf >= lo) & ((conf < lo + 1 / bins) if lo < 1 - 1 / bins else (conf <= 1))
        if m.any():
            e += m.mean() * abs(correct[m].mean() - conf[m].mean())
    return float(e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--web", required=True, help="folder with web_images.csv and images/")
    args = ap.parse_args()
    web = Path(args.web).expanduser()
    spec, cfg = load_spec(), load_config()
    four = load_model("four_class", spec, cfg.four_class_checkpoint, cfg.four_class_sha256)
    ood = load_ood(cfg.ood_calibration, four.sha256)

    rows = []
    for r in csv.DictReader(open(web / "web_images.csv")):
        stem = Path(r["file"]).stem
        if "_".join(stem.split("_")[:2]) in NEAR_DUPLICATES:
            continue
        img = load_upload((web / r["file"]).read_bytes(), cfg.max_upload_mb << 20)
        res = score_image(Path(r["file"]).name, img, four, ood=ood)
        s, d = res.safety, res.decision
        rows.append({"image": Path(r["file"]).name, "expected": r["expected_four_class_label"], "predicted": d["label"],
                     "correct": d["label"] == r["expected_four_class_label"], "confidence_before": round(d["top_score"], 4),
                     "confidence_after": round(s["shift_top"], 4), "unknown_photo_score": round(s["ood_score"], 4),
                     "status": s["status"]})
        print(rows[-1])

    n = len(rows)
    cor = np.array([r["correct"] for r in rows])
    before = np.array([r["confidence_before"] for r in rows]); after = np.array([r["confidence_after"] for r in rows])
    status = np.array([r["status"] for r in rows])
    answered = status == "answered"
    wrong_confident = lambda c: int(((~cor) & (c >= 0.9)).sum())
    summary = [
        ("Photos", n, n),
        ("Accuracy of the predicted class (unchanged)", f"{cor.mean():.3f}", f"{cor.mean():.3f}"),
        ("Photos given an estimate", int((before >= four.low_confidence_threshold).sum()), int(answered.sum())),
        ("Flagged as unfamiliar photo", "-", int((status == "unfamiliar").sum())),
        ("Said not sure", int((before < four.low_confidence_threshold).sum()), int((status == "not_sure").sum())),
        ("Accuracy on photos given an estimate", f"{cor.mean():.3f}",
         f"{cor[answered].mean():.3f}" if answered.any() else "n/a"),
        ("Wrong answers shown with score >= 0.9", wrong_confident(before), wrong_confident(np.where(answered, after, 0))),
        ("Mean score on wrong answers", f"{before[~cor].mean():.3f}" if (~cor).any() else "n/a",
         f"{after[~cor].mean():.3f}" if (~cor).any() else "n/a"),
        ("Calibration error (ECE, all photos)", f"{ece(before, cor):.3f}", f"{ece(after, cor):.3f}"),
    ]
    flag = status == "unfamiliar"
    per_class = []
    for c in four.class_names:
        m = np.array([r["expected"] == c for r in rows])
        per_class.append((four.display_names[c], int(m.sum()), int((cor & m).sum()), int((flag & m).sum()),
                          int((cor & m & answered).sum()), int((~cor & m & answered).sum())))

    out = APP / "docs"
    with open(out / "ood_web_eval.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    lines = ["# Unknown-photo check on the web photos", "",
             f"{n} web photos (4 near-duplicates of training images left out). Read once; no threshold or temperature "
             f"was chosen on them. Method {ood.method}, threshold {ood.threshold:.4f}, cautious temperature "
             f"{ood.T_shift:.3f}, not-sure limit {ood.not_sure_threshold_shift:.2f} (all from Notebook 08). "
             f"Statistics file SHA-256 `{ood.sha256}`.", "",
             "| | Before (v2 as shipped) | After (check + cautious scores) |", "|---|---|---|"]
    lines += [f"| {a} | {b} | {c} |" for a, b, c in summary]
    lines += ["", "| Class | Photos | Correct class | Flagged unfamiliar | Answered and right | Answered and wrong |",
              "|---|---|---|---|---|---|"]
    lines += [f"| {a} | {b} | {c} | {d} | {e} | {f} |" for a, b, c, d, e, f in per_class]
    lines += ["", "Per-photo results: `ood_web_eval.csv`."]
    (out / "OOD_WEB_EVAL.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
