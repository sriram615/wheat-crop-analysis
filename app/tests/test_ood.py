"""Unknown-photo check and shift-aware scores (Notebook 08 file format), with stand-in checkpoints."""
import io
import sys
from pathlib import Path

import numpy as np
import pytest
import torch

APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP)); sys.path.insert(0, str(APP / "tests"))
from test_app_pipeline import SPEC, V2_CONFIG, V2_EXTRA, jpeg_with_rotation_tag, make_standin  # noqa: E402
from wheat_app.models import load_model, predict  # noqa: E402
from wheat_app.ood import OODError, assess, load_ood, logits_and_features  # noqa: E402
from wheat_app.preprocessing import load_upload, model_input  # noqa: E402
from wheat_app.report import result_card  # noqa: E402
from wheat_app.scoring import result_row, score_image, status_label  # noqa: E402


@pytest.fixture(scope="module")
def four(tmp_path_factory):
    d = tmp_path_factory.mktemp("ck_ood")
    s = make_standin(d / "four.pt", 4, V2_CONFIG, V2_EXTRA)
    return load_model("four_class", SPEC, d / "four.pt", s)


@pytest.fixture(scope="module")
def x(four):
    img = load_upload(jpeg_with_rotation_tag(), 20 << 20)
    return img, model_input(img, 320, 320, True, four.pipeline)[0]


def write_npz(path, four, method, threshold, T=2.0, tau=0.5, **extra):
    base = dict(method=np.array(method), threshold=np.array(threshold), T_shift=np.array(T),
                not_sure_threshold_shift=np.array(tau), T_validation=np.array(0.6034), knn_k=np.array(3),
                class_names=np.array(["healthy", "yellow_rust", "septoria", "other_wheat_condition"]),
                model_sha256=np.array(four.sha256))
    base.update(extra)
    np.savez_compressed(path, **base)
    return path


def test_features_match_classifier_and_scores_unchanged(four, x):
    _, t = x
    logits, f = logits_and_features(four, t)
    assert f.shape == (768,)
    with torch.no_grad():  # final Linear applied to the hooked features reproduces the logits
        again = four.model.classifier[2](torch.tensor(f)[None])[0].numpy()
    assert np.allclose(again, logits, atol=1e-4)
    p = predict(four, t)
    assert np.allclose(torch.softmax(torch.tensor(logits) / four.temperature, 0).numpy(), p, atol=1e-6)


@pytest.mark.parametrize("method", ["mahalanobis", "knn_cosine", "energy"])
def test_methods_flag_far_photos(four, x, tmp_path, method):
    _, t = x
    logits, f = logits_and_features(four, t)
    extra = {}
    if method == "mahalanobis":
        extra = {"means": np.stack([f] * 4).astype(np.float32), "precision": np.eye(768, dtype=np.float32)}
    if method == "knn_cosine":
        extra = {"bank": np.stack([f, f, f]).astype(np.float16)}
    near = load_ood(write_npz(tmp_path / "a.npz", four, method, threshold=1e6 if method == "energy" else 0.01, **extra),
                    four.sha256)
    a = assess(near, logits, f, four.class_names)
    assert not a["unfamiliar"] and a["status"] in ("answered", "not_sure")
    far = load_ood(write_npz(tmp_path / "b.npz", four, method, threshold=-1e6, **extra), four.sha256)
    assert assess(far, logits, f, four.class_names)["status"] == "unfamiliar"


def test_shift_temperature_softens_but_keeps_order(four, x, tmp_path):
    _, t = x
    logits, f = logits_and_features(four, t)
    cal = load_ood(write_npz(tmp_path / "c.npz", four, "energy", 1e6, T=3.0, tau=0.0), four.sha256)
    a = assess(cal, logits, f, four.class_names)
    orig = torch.softmax(torch.tensor(logits) / four.temperature, 0).numpy()
    assert int(np.argmax(a["shift_probs"])) == int(np.argmax(orig))
    assert a["shift_top"] <= orig.max() + 1e-9 and abs(sum(a["shift_probs"]) - 1) < 1e-9
    hi = load_ood(write_npz(tmp_path / "d.npz", four, "energy", 1e6, T=3.0, tau=0.99), four.sha256)
    assert assess(hi, logits, f, four.class_names)["status"] == "not_sure"


def test_refuses_other_checkpoint_bad_method_and_pickles(four, tmp_path):
    p = write_npz(tmp_path / "e.npz", four, "energy", 0.0)
    with pytest.raises(OODError, match="different checkpoint"):
        load_ood(p, "0" * 64)
    with pytest.raises(OODError, match="Unknown method"):
        load_ood(write_npz(tmp_path / "f.npz", four, "magic", 0.0), four.sha256)
    np.savez(tmp_path / "g.npz", method=np.array([{"x": 1}], dtype=object))
    with pytest.raises(ValueError):  # object arrays need pickle, which is refused
        load_ood(tmp_path / "g.npz", four.sha256)
    with pytest.raises(OODError, match="not found"):
        load_ood(tmp_path / "missing.npz", four.sha256)


def test_scoring_csv_and_card_with_check(four, x, tmp_path):
    img, _ = x
    cal = load_ood(write_npz(tmp_path / "h.npz", four, "energy", -1e6), four.sha256)
    r = score_image("leaf.jpg", img, four, ood=cal)
    assert status_label(r, four) == "Unfamiliar photo"
    row = result_row(r, four, None)
    assert row["status"] == "unfamiliar" and row["unfamiliar_photo"] is True
    assert all(f"cautious_prob_{n}" in row for n in four.class_names)
    assert r.four_probs == predict(four, model_input(img, 320, 320, True, four.pipeline)[0])  # original scores kept
    pdf = result_card(r, img.oriented, four)
    assert pdf[:5] == b"%PDF-"
    plain = score_image("leaf.jpg", img, four)
    assert plain.safety is None and "status" not in result_row(plain, four, None)
