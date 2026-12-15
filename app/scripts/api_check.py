"""Check the React app's API against the direct wheat_app code path with the REAL checkpoints.

Scores every sample image (and any extra folder given) through /api/analyze and directly through
wheat_app.scoring.score_image, and reports the largest score difference. Run from the app folder:

    .venv/bin/python scripts/api_check.py [extra_image_folder]
"""
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))

from fastapi.testclient import TestClient  # noqa: E402

import api.main as M  # noqa: E402
from wheat_app.preprocessing import load_upload  # noqa: E402
from wheat_app.scoring import score_image  # noqa: E402

four = M.MODELS.get_four()
if four is None:
    sys.exit(f"Four-class model not loaded: {M.MODELS.four_err}")
client = TestClient(M.app)
files = sorted(p for p in M.CFG.sample_images_dir.rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
if len(sys.argv) > 1:
    files += sorted(p for p in Path(sys.argv[1]).rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
worst, same = 0.0, 0
for p in files:
    data = p.read_bytes()
    r = client.post("/api/analyze", files={"file": (p.name, data, "image/jpeg")}, data={"heatmaps": "false"}).json()
    ref = score_image(p.name, load_upload(data, M.MAX_BYTES), four, None, ood=M.MODELS.ood)
    ref_probs = ref.safety["shift_probs"] if ref.safety is not None else ref.four_probs
    got = {s["name"]: s["score"] for s in r["four"]["scores"]}
    diff = max(abs(got[n] - v) for n, v in zip(four.class_names, ref_probs))
    worst = max(worst, diff)
    same += r["four"]["label"] == ref.decision["label"]
    print(f"{p.name[:50]:50s} {r['four']['display']:24s} {r['four']['top_score']:.3f}  diff {diff:.1e}")
print(f"\n{same}/{len(files)} same class, largest score difference {worst:.1e}")
sys.exit(0 if same == len(files) and worst < 1e-5 else 1)
