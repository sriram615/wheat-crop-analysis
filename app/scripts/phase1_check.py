"""Check that the Phase 1 batch path gives the same answers as the app did in the 6 Dec parity check.

    python scripts/phase1_check.py --images sample_images/kaggle_four_class sample_images/yellowrust19 ../web_test/images

Scores every image named in docs/parity_results_v2_2026-12-06.csv that can be found in the given
folders through wheat_app.scoring.score_files (the batch page's code), then compares the predicted
class and confidence with that file's app_pred / app_conf columns. Also writes a sample CSV, ZIP
and PDF card to docs/phase1_check/ so the exports can be opened and looked at.
"""
import argparse
import csv
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))
from wheat_app.config import load_config, load_spec  # noqa: E402
from wheat_app.models import load_model  # noqa: E402
from wheat_app.preprocessing import load_upload  # noqa: E402
from wheat_app.report import result_card  # noqa: E402
from wheat_app.scoring import build_zip, result_row, rows_to_csv, score_files  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", nargs="+", required=True)
    ap.add_argument("--ref", default=str(APP / "docs/parity_results_v2_2026-12-06.csv"))
    args = ap.parse_args()
    spec, cfg = load_spec(), load_config()
    four = load_model("four_class", spec, cfg.four_class_checkpoint, cfg.four_class_sha256)
    yr = load_model("yr19_severity", spec, cfg.yr19_checkpoint, spec["models"]["yr19_severity"]["checkpoint_sha256"])

    ref = [r for r in csv.DictReader(open(args.ref)) if r["model"] == "four_class_v2"]
    found = {}
    for d in args.images:
        for p in Path(d).expanduser().iterdir():
            found.setdefault(p.name, p)
    todo = [(r, found[r["image"]]) for r in ref if r["image"] in found]
    print(f"{len(todo)} of {len(ref)} reference images found")
    results = score_files([(p.name, p.read_bytes()) for _, p in todo], four, yr, cfg.max_upload_mb << 20,
                          heatmaps=True, progress=lambda i, n, name: print(f"  {i}/{n} {name}") if i % 10 == 0 else None)
    same, worst = 0, 0.0
    for (r, _), res in zip(todo, results):
        diff = abs(res.decision["top_score"] - float(r["app_conf"]))
        worst = max(worst, diff)
        ok = res.decision["label"] == r["app_pred"]
        same += ok
        if not ok or diff > 0.001:
            print(f"  DIFF {r['image']}: {res.decision['label']} {res.decision['top_score']:.4f} vs "
                  f"{r['app_pred']} {r['app_conf']}")
    print(f"class match {same}/{len(todo)}, largest confidence difference {worst:.5f}")

    out = APP / "docs/phase1_check"
    out.mkdir(parents=True, exist_ok=True)
    (out / "batch_results.csv").write_bytes(rows_to_csv([result_row(r, four, yr) for r in results]))
    (out / "batch_results.zip").write_bytes(build_zip(results[:5], four, yr, heatmaps=True, cards=True,
                                                      readme="Phase 1 check sample"))
    first = todo[0][1]
    img = load_upload(first.read_bytes(), cfg.max_upload_mb << 20)
    (out / "sample_card.pdf").write_bytes(result_card(results[0], img.oriented, four, yr))
    flagged = sum(1 for r in results if r.quality and not r.quality.ok)
    print(f"photo warnings on {flagged} of {len(results)} images; exports written to {out}")
    return 0 if same == len(todo) and worst <= 0.001 else 1


if __name__ == "__main__":
    sys.exit(main())
