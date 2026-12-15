"""API tests with random-weight stand-in checkpoints (no real weights needed).

Checks that every endpoint the React app uses works, and that /api/analyze returns exactly the
scores of wheat_app.scoring.score_image (the direct Python code path).
"""
import io
import sys
import zipfile
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))
sys.path.insert(0, str(APP / "tests"))

from fastapi.testclient import TestClient  # noqa: E402

import api.main as M  # noqa: E402
from test_app_pipeline import V2_CONFIG, V2_EXTRA, jpeg_with_rotation_tag, make_standin  # noqa: E402
from wheat_app.models import load_model  # noqa: E402
from wheat_app.preprocessing import load_upload  # noqa: E402
from wheat_app.scoring import score_image  # noqa: E402


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    d = tmp_path_factory.mktemp("ckpt")
    s4 = make_standin(d / "four.pt", 4, V2_CONFIG, V2_EXTRA)
    s6 = make_standin(d / "yr19.pt", 6, {"run_id": "convnext_tiny_highres_v1", "input_width_height": [896, 128]},
                      {"best_epoch": 8, "split_manifest_sha256": "a402ca75012558480c1d080311dbcf98a738598a5006a1d4200fb594aa2e1288"})
    M.MODELS.four = load_model("four_class", M.SPEC, d / "four.pt", s4)
    M.MODELS.yr = load_model("yr19_severity", M.SPEC, d / "yr19.pt", s6)
    M.MODELS._tried_four = M.MODELS._tried_yr = True
    M.MODELS.ood, M.MODELS.ood_err = None, "test"
    return TestClient(M.app)


def test_status_dashboard_i18n_samples(client):
    s = client.get("/api/status").json()
    assert s["four_class"]["loaded"] and s["four_class"]["run_id"] == "convnext_tiny_multisource_four_class_v2"
    d = client.get("/api/dashboard").json()
    assert d["train_total"] > 13000 and len(d["locked_test"]) == 5
    i = client.get("/api/i18n").json()
    assert set(i["langs"]) >= {"en", "hi", "pa"}
    samples = client.get("/api/samples").json()
    assert samples and client.get(samples[0]["thumb"]).status_code == 200
    assert client.get("/api/samples/image", params={"file": "../wheat_app/config.py"}).status_code == 404


def test_analyze_matches_direct_code_path(client):
    data = jpeg_with_rotation_tag(900, 400)
    r = client.post("/api/analyze", files={"file": ("leaf.jpg", data, "image/jpeg")},
                    data={"yr19": "true", "heatmaps": "true", "leaf_scan": "true", "lang": "hi"}).json()
    ref = score_image("leaf.jpg", load_upload(data, 20 << 20), M.MODELS.four, M.MODELS.yr, heatmaps=False)
    got = {s["name"]: s["score"] for s in r["four"]["scores"]}
    for n, p in zip(M.MODELS.four.class_names, ref.four_probs):
        assert got[n] == pytest.approx(p, abs=1e-6)
    assert r["four"]["label"] == ref.decision["label"]
    assert r["yr19"]["top"] == ref.yr_top
    assert r["scan"]["pieces"] > 0 and r["four"]["heatmap"].startswith("data:image/png")
    assert r["advice"] and r["advice"]["kcc_number"]
    rid = r["id"]
    pdf = client.get(f"/api/report/{rid}.pdf")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    h = client.post("/api/heatmap", json={"id": rid, "model": "four", "cls": "septoria"}).json()
    assert h["heatmap"].startswith("data:image/png")
    assert client.get("/api/suggest-rotation", params={"rid": rid}).json()["rotate"] in (0, 90)
    ctx = client.get("/api/chat/context", params={"rid": rid}).json()["context"]
    assert "Four-class estimate" in ctx


def test_crop_rotate_and_bad_uploads(client):
    data = jpeg_with_rotation_tag(900, 400)
    r = client.post("/api/analyze", files={"file": ("a.jpg", data, "image/jpeg")},
                    data={"rotate": "90", "crop_left": "0.1"}).json()
    assert r["adjusted"] is True
    assert client.post("/api/analyze", files={"file": ("x.jpg", b"not an image", "image/jpeg")}).status_code == 422
    assert client.post("/api/analyze", data={"rotate": "0"}).status_code == 400
    assert client.post("/api/analyze", files={"file": ("a.jpg", data, "image/jpeg")}, data={"rotate": "45"}).status_code == 422


def test_chat_and_vision_need_a_key(client, monkeypatch):
    monkeypatch.setattr(M.chat, "get_api_key", lambda: None)
    rid = client.post("/api/analyze", data={"sample": client.get("/api/samples").json()[0]["file"]}).json()["id"]
    assert client.post("/api/chat", json={"id": rid, "history": [{"role": "user", "content": "hi"}]}).status_code == 503
    assert client.post("/api/vision", json={"id": rid}).status_code == 503
    assert client.post("/api/chat", json={"id": "gone", "history": []}).status_code == 404


def test_batch_csv_zip(client):
    files = [("files", (f"p{i}.jpg", jpeg_with_rotation_tag(400 + i * 50, 300), "image/jpeg")) for i in range(3)]
    files.append(("files", ("bad.jpg", b"nope", "image/jpeg")))
    jid = client.post("/api/batch", files=files, data={"leaf_scan": "true"}).json()["id"]
    import time
    for _ in range(300):
        st = client.get(f"/api/batch/{jid}").json()
        if st["finished"]:
            break
        time.sleep(0.2)
    assert st["finished"] and len(st["rows"]) == 4
    assert [r["status_label"] for r in st["rows"]].count("Error") == 1
    csv = client.get(f"/api/batch/{jid}/csv").text
    assert csv.startswith("image,") and csv.count("\n") == 5
    z = zipfile.ZipFile(io.BytesIO(client.get(f"/api/batch/{jid}/zip").content))
    assert "results.csv" in z.namelist() and sum(n.startswith("cards/") for n in z.namelist()) == 3
