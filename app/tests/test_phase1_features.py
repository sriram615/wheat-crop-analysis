"""Phase 1 tests: photo-quality check, crop/rotate helper, batch scoring, CSV/ZIP export, PDF card.

Uses the same random-weight stand-in checkpoints as test_app_pipeline.py; no real weights needed.
"""
import csv
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageFilter

APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))
sys.path.insert(0, str(APP / "tests"))

from test_app_pipeline import (SPEC, V2_CONFIG, V2_EXTRA, jpeg_with_rotation_tag,  # noqa: E402
                               make_standin, png_bytes)
from wheat_app.adjust import Adjustment, apply, landscape_rotation, to_png_bytes  # noqa: E402
from wheat_app.models import load_model, predict  # noqa: E402
from wheat_app.preprocessing import load_upload, model_input  # noqa: E402
from wheat_app.quality import assess  # noqa: E402
from wheat_app.report import result_card  # noqa: E402
from wheat_app.scoring import build_zip, result_row, rows_to_csv, score_files, score_image  # noqa: E402


@pytest.fixture(scope="module")
def lms(tmp_path_factory):
    d = tmp_path_factory.mktemp("ckpt1")
    s4 = make_standin(d / "four.pt", 4, V2_CONFIG, V2_EXTRA)
    s6 = make_standin(d / "yr.pt", 6, {"run_id": "convnext_tiny_highres_v1", "input_width_height": [896, 128]},
                      {"best_epoch": 8, "split_manifest_sha256": "a402ca75012558480c1d080311dbcf98a738598a5006a1d4200fb594aa2e1288"})
    return load_model("four_class", SPEC, d / "four.pt", s4), load_model("yr19_severity", SPEC, d / "yr.pt", s6)


def textured(w=800, h=600, seed=1):
    rng = np.random.default_rng(seed)
    base = np.zeros((h, w, 3), np.uint8)
    base[..., 1] = 100
    base += rng.integers(0, 60, (h, w, 1), dtype=np.uint8)  # fine detail
    base += np.linspace(0, 90, w, dtype=np.float32).astype(np.uint8)[None, :, None]  # leaf-to-background contrast
    return Image.fromarray(base)


def jpeg(im):
    b = io.BytesIO(); im.save(b, "JPEG", quality=92); return b.getvalue()


# ---------------- quality ----------------

def test_quality_sharp_photo_has_no_warnings():
    assert assess(textured()).ok


def test_quality_flags_blur_dark_bright_small():
    assert any("blurry" in w for w in assess(textured().filter(ImageFilter.GaussianBlur(6))).warnings)
    assert any("dark" in w for w in assess(Image.new("RGB", (600, 400), (10, 12, 8))).warnings)
    assert any("bright" in w for w in assess(Image.new("RGB", (600, 400), (250, 250, 250))).warnings)
    assert any("Small image" in w for w in assess(textured(100, 80)).warnings)


# ---------------- crop / rotate ----------------

def test_identity_adjustment_keeps_original_scores(lms):
    four, _ = lms
    data = jpeg_with_rotation_tag(640, 300, 6)
    assert Adjustment().is_identity
    img = load_upload(data, 20 << 20)
    r = score_image("x", img, four)
    assert r.four_probs == predict(four, model_input(img, 320, 320, True, four.pipeline)[0])


def test_rotate_and_crop_geometry():
    im = Image.new("RGB", (400, 200), (0, 0, 0))
    im.putpixel((0, 0), (255, 0, 0))  # top-left marker
    r = apply(im, Adjustment(rotate=90))
    assert r.size == (200, 400) and r.getpixel((199, 0)) == (255, 0, 0)  # clockwise: top-left -> top-right
    assert apply(im, Adjustment(left=0.25, right=0.25, top=0.1, bottom=0.1)).size == (200, 160)
    assert landscape_rotation(Image.new("RGB", (100, 300))) == 90
    assert landscape_rotation(Image.new("RGB", (300, 100))) == 0
    with pytest.raises(ValueError):
        apply(im, Adjustment(rotate=45))
    with pytest.raises(ValueError):
        apply(im, Adjustment(left=0.49, right=0.49))


def test_adjusted_image_scores_as_shown_for_both_models(lms):
    four, yr = lms
    img = load_upload(jpeg_with_rotation_tag(300, 640, 1), 20 << 20)
    adj_bytes = to_png_bytes(apply(img.oriented, Adjustment(rotate=90)))
    adj = load_upload(adj_bytes, 20 << 20)
    assert adj.raw.size == adj.oriented.size == (640, 300)  # no EXIF left: YR19 sees the rotation too
    r = score_image("x", adj, four, yr)
    assert len(r.four_probs) == 4 and len(r.yr_probs) == 6


# ---------------- batch + export ----------------

def test_batch_keeps_going_on_bad_files_and_matches_single(lms):
    four, yr = lms
    good1, good2 = jpeg(textured(seed=2)), jpeg_with_rotation_tag()
    files = [("a.jpg", good1), ("broken.jpg", b"nope"), ("b.jpg", good2), ("tiny.png", png_bytes(10, 10))]
    seen = []
    res = score_files(files, four, yr, 20 << 20, heatmaps=True, progress=lambda i, n, name: seen.append(i))
    assert [r.error is None for r in res] == [True, False, True, False]
    assert seen == [0, 1, 2, 3, 4]
    single = score_image("b.jpg", load_upload(good2, 20 << 20), four, yr)
    assert res[2].four_probs == single.four_probs and res[2].yr_probs == single.yr_probs
    assert res[0].four_overlay.size == (320, 320) and res[0].yr_overlay.size == (896, 128)


def test_csv_columns_and_values(lms):
    four, yr = lms
    res = score_files([("a.jpg", jpeg(textured())), ("bad.png", b"x")], four, yr, 20 << 20)
    rows = [result_row(r, four, yr) for r in res]
    parsed = list(csv.DictReader(io.StringIO(rows_to_csv(rows).decode())))
    assert len(parsed) == 2
    cols = parsed[0].keys()
    for c in ["image", "predicted", "not_sure", "confidence", "yr19_top", "quality_ok", "sha1"]:
        assert c in cols
    for n in four.class_names:  # same names as predict_cli.py
        assert f"prob_{n}" in cols
    assert abs(sum(float(parsed[0][f"prob_{n}"]) for n in four.class_names) - 1) < 1e-4
    assert parsed[1]["error"] and parsed[1]["predicted"] == ""


def test_zip_has_csv_cards_and_heatmaps(lms):
    four, yr = lms
    res = score_files([("leaf one.jpg", jpeg(textured())), ("bad.png", b"x")], four, yr, 20 << 20, heatmaps=True)
    z = zipfile.ZipFile(io.BytesIO(build_zip(res, four, yr, heatmaps=True, cards=True, readme="hi")))
    names = set(z.namelist())
    assert {"results.csv", "README.txt", "cards/001_leaf_one.pdf",
            "heatmaps/001_leaf_one_four_class.png", "heatmaps/001_leaf_one_yellowrust19.png"} <= names
    assert not any(n.startswith("cards/002") for n in names)  # failed file gets no card
    assert z.read("cards/001_leaf_one.pdf")[:5] == b"%PDF-"


# ---------------- PDF ----------------

@pytest.mark.parametrize("with_yr,heat", [(False, False), (True, True)])
def test_pdf_card(lms, with_yr, heat):
    four, yr = lms
    img = load_upload(jpeg_with_rotation_tag(300, 900, 6), 20 << 20)
    r = score_image("Türkiye leaf – test.jpg", img, four, yr if with_yr else None, heatmaps=heat)
    pdf = result_card(r, img.oriented, four, yr if with_yr else None, note="cropped")
    assert pdf[:5] == b"%PDF-" and len(pdf) > 5000
    assert b"/Count 1" in pdf  # fits on one page


def test_pdf_card_not_sure(lms):
    four, _ = lms
    img = load_upload(jpeg(textured()), 20 << 20)
    r = score_image("x.jpg", img, four)
    r.decision = {**r.decision, "not_sure": True}
    assert result_card(r, img.oriented, four)[:5] == b"%PDF-"
