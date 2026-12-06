"""Checkpoint-free tests: stand-in checkpoints with random weights and the real file layout.

Run from the app folder:  python -m pytest -q tests
"""
import io
import json
import sys
from pathlib import Path

import pytest
import torch
import torch.nn as nn
from PIL import Image, ImageOps
from torchvision import models, transforms

APP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(APP))

from wheat_app.config import load_spec  # noqa: E402
from wheat_app.models import CheckpointError, decide, load_model, predict, sha256_file  # noqa: E402
from wheat_app.preprocessing import PAD_RGB, UploadError, load_upload, model_input  # noqa: E402

SPEC = load_spec()
CLASSES4 = ["healthy", "yellow_rust", "septoria", "other_wheat_condition"]


# ---- notebook code copied verbatim (NB07 cells 6 and 9, NB04 cell 4) for parity ----
MEAN = [0.485, 0.456, 0.406]; STD = [0.229, 0.224, 0.225]
NB_PAD = (124, 116, 104)

CACHE_MAX_LONG, CACHE_MAX_SHORT = 1024, 512

def nb07_cache_one(src, dst):  # NB07 cell 6, minus the phash and error handling
    with Image.open(src) as im:
        if im.format == 'JPEG': im.draft('RGB', (CACHE_MAX_LONG * 2, CACHE_MAX_LONG * 2))
        im = ImageOps.exif_transpose(im).convert('RGB')
        w, h = im.size; s = min(1.0, CACHE_MAX_LONG / max(w, h), CACHE_MAX_SHORT / min(w, h))
        if s < 1: im = im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.Resampling.LANCZOS)
        im.save(dst, 'JPEG', quality=95)

class NBLetterboxFit:  # NB07 cell 9
    def __init__(self, size, fill=NB_PAD): self.size, self.fill = size, fill
    def __call__(self, im):
        im = im.convert('RGB'); w, h = im.size; s = self.size / max(w, h)
        im = im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.Resampling.BICUBIC)
        canvas = Image.new('RGB', (self.size, self.size), self.fill)
        canvas.paste(im, ((self.size - im.width) // 2, (self.size - im.height) // 2)); return canvas

class NBPreserveLeafAspect:
    def __init__(self, width, height, fill=NB_PAD): self.width, self.height, self.fill = width, height, fill
    def __call__(self, image):
        image = image.convert('RGB')
        image.thumbnail((self.width, self.height), Image.Resampling.LANCZOS)
        canvas = Image.new('RGB', (self.width, self.height), self.fill)
        canvas.paste(image, ((self.width - image.width) // 2, (self.height - image.height) // 2))
        return canvas

nb07_eval = transforms.Compose([NBLetterboxFit(320), transforms.ToTensor(), transforms.Normalize(MEAN, STD)])
nb04_eval = transforms.Compose([NBPreserveLeafAspect(896, 128), transforms.ToTensor(), transforms.Normalize(MEAN, STD)])


def jpeg_with_rotation_tag(w=640, h=300, orientation=6):
    img = Image.new("RGB", (w, h))
    for x in range(w):
        for y in range(0, h, 7):
            img.putpixel((x, y), (x % 256, (y * 3) % 256, 90))
    exif = Image.Exif(); exif[0x0112] = orientation
    buf = io.BytesIO(); img.save(buf, "JPEG", exif=exif.tobytes(), quality=92)
    return buf.getvalue()


def png_bytes(w, h, color=(30, 160, 40)):
    buf = io.BytesIO(); Image.new("RGB", (w, h), color).save(buf, "PNG"); return buf.getvalue()


# ---------------- preprocessing ----------------

def test_pad_colour_matches_notebooks():
    assert PAD_RGB == NB_PAD


def nb07_reference(data, tmp_path):
    src = tmp_path / "src.bin"; dst = tmp_path / "cache.jpg"
    src.write_bytes(data); nb07_cache_one(src, dst)
    with Image.open(dst) as im:  # CachedImages.__getitem__
        return nb07_eval(im.convert('RGB')).unsqueeze(0)


# sizes cover: small (enlarged), wide and tall with EXIF rotation, above the 1024/512 cache limits, and
# big enough for JPEG draft decoding (> 4096 px)
@pytest.mark.parametrize("size", [(640, 300), (100, 900), (50, 40), (1800, 1200), (5000, 700)])
def test_four_class_v2_tensor_matches_nb07(size, tmp_path):
    data = jpeg_with_rotation_tag(*size)
    img = load_upload(data, 20 << 20)
    ours, prev = model_input(img, 320, 320, exif_transpose=True, pipeline="v2_cache_fit")
    assert ours.shape == (1, 3, 320, 320) and prev.size == (320, 320)
    assert torch.equal(ours, nb07_reference(data, tmp_path))


def test_four_class_v2_png_matches_nb07(tmp_path):
    buf = io.BytesIO(); Image.new("RGBA", (700, 450), (30, 160, 40, 200)).save(buf, "PNG")
    img = load_upload(buf.getvalue(), 20 << 20)
    ours, _ = model_input(img, 320, 320, True, "v2_cache_fit")
    assert torch.equal(ours, nb07_reference(buf.getvalue(), tmp_path))


def test_spec_v2_values():
    m = SPEC["models"]["four_class"]
    assert m["run_id"] == "convnext_tiny_multisource_four_class_v2" and m["class_names"] == CLASSES4
    assert (m["input_width"], m["input_height"], m["preprocessing_pipeline"]) == (320, 320, "v2_cache_fit")
    assert m["softmax_temperature"] == 0.6033947467803955 and m["low_confidence_threshold"] == 0.3
    assert "decision_policy" not in m  # the v1 0.88 rule must not come back


@pytest.mark.parametrize("size", [(2000, 300), (300, 2000), (90, 40)])
def test_yr19_tensor_matches_nb04_without_exif(size):
    data = jpeg_with_rotation_tag(*size)
    img = load_upload(data, 20 << 20)
    ours, _ = model_input(img, 896, 128, exif_transpose=False)
    with Image.open(io.BytesIO(data)) as im:
        ref = nb04_eval(im.convert('RGB')).unsqueeze(0)
    assert ours.shape == (1, 3, 128, 896)
    assert torch.equal(ours, ref)


def test_exif_rotation_only_applied_to_four_class():
    img = load_upload(jpeg_with_rotation_tag(640, 300, orientation=6), 20 << 20)
    assert img.raw.size == (640, 300)
    assert img.oriented.size == (300, 640)


def test_upload_rejections():
    with pytest.raises(UploadError):
        load_upload(b"", 1 << 20)
    with pytest.raises(UploadError):
        load_upload(b"not an image at all", 1 << 20)
    with pytest.raises(UploadError):
        load_upload(png_bytes(20, 20), 1 << 20)  # too small
    with pytest.raises(UploadError):
        load_upload(png_bytes(400, 400), 100)  # too large in bytes
    good = jpeg_with_rotation_tag()
    with pytest.raises(UploadError):
        load_upload(good[: len(good) // 2], 1 << 20)  # truncated
    buf = io.BytesIO(); Image.new("RGB", (64, 64)).save(buf, "GIF")
    with pytest.raises(UploadError):
        load_upload(buf.getvalue(), 1 << 20)  # wrong format


# ---------------- decision ----------------

def test_decision_is_plain_argmax_with_not_sure():
    # yellow rust top at 0.80: v2 reports it (no 0.88 override any more)
    d = decide([0.05, 0.80, 0.10, 0.05], CLASSES4, 0.3)
    assert d["label"] == "yellow_rust" and not d["not_sure"]
    # top score under the threshold -> not sure, closest class still named
    d = decide([0.28, 0.26, 0.24, 0.22], CLASSES4, 0.3)
    assert d["label"] == "healthy" and d["not_sure"]
    # exactly at the threshold counts as answered (NB07 uses >= tau for accepted)
    assert not decide([0.3, 0.25, 0.25, 0.2], CLASSES4, 0.3)["not_sure"]
    assert not decide([0.2, 0.2, 0.2, 0.4], CLASSES4, None)["not_sure"]


# ---------------- checkpoints (stand-ins with random weights) ----------------

def make_standin(path, n, config, extra):
    torch.manual_seed(0)
    m = models.convnext_tiny(weights=None); m.classifier[2] = nn.Linear(768, n)
    torch.save({"model_state_dict": m.state_dict(), "config": config, **extra}, path)
    return sha256_file(path)


V2_CONFIG = {"run_id": "convnext_tiny_multisource_four_class_v2", "classes": CLASSES4, "image_size": 320}
V2_EXTRA = {"temperature": 0.6033947467803955, "low_confidence_threshold": 0.3, "class_names": CLASSES4, "selected_epoch": 6}


@pytest.fixture(scope="module")
def standins(tmp_path_factory):
    d = tmp_path_factory.mktemp("ckpt")
    f4 = d / "four.pt"; f6 = d / "yr19.pt"
    s4 = make_standin(f4, 4, V2_CONFIG, V2_EXTRA)
    s6 = make_standin(f6, 6, {"run_id": "convnext_tiny_highres_v1", "input_width_height": [896, 128]},
                      {"best_epoch": 8, "split_manifest_sha256": "a402ca75012558480c1d080311dbcf98a738598a5006a1d4200fb594aa2e1288"})
    return f4, s4, f6, s6


def test_unpinned_checkpoint_is_not_unpickled(standins):
    f4, s4, _, _ = standins
    with pytest.raises(CheckpointError, match=s4):
        load_model("four_class", SPEC, f4, None)


def test_hash_mismatch_refused(standins):
    _, _, f6, _ = standins
    # the stand-in is not the real YR19 checkpoint, so the pinned spec hash must refuse it
    with pytest.raises(CheckpointError, match="mismatch"):
        load_model("yr19_severity", SPEC, f6, SPEC["models"]["yr19_severity"]["checkpoint_sha256"])


def test_wrong_class_order_refused(tmp_path):
    f = tmp_path / "bad.pt"
    s = make_standin(f, 4, {**V2_CONFIG, "classes": list(reversed(CLASSES4))}, V2_EXTRA)
    with pytest.raises(CheckpointError, match="config.classes"):
        load_model("four_class", SPEC, f, s)


def test_v1_checkpoint_or_wrong_temperature_refused(tmp_path):
    f = tmp_path / "v1.pt"
    s = make_standin(f, 4, {"run_id": "convnext_tiny_kaggle_four_class_v1", "classes": CLASSES4, "image_size": 224}, {"best_epoch": 6})
    with pytest.raises(CheckpointError, match="run_id"):
        load_model("four_class", SPEC, f, s)
    s = make_standin(f, 4, V2_CONFIG, {**V2_EXTRA, "temperature": 1.0})
    with pytest.raises(CheckpointError, match="temperature"):
        load_model("four_class", SPEC, f, s)


def test_end_to_end_with_standins(standins):
    f4, s4, f6, s6 = standins
    four = load_model("four_class", SPEC, f4, s4)
    yr = load_model("yr19_severity", SPEC, f6, s6)
    assert four.warnings == [] and yr.warnings == []
    assert (four.pipeline, four.width, four.temperature, four.low_confidence_threshold, four.best_epoch) == ("v2_cache_fit", 320, 0.6033947467803955, 0.3, 6)
    assert (yr.pipeline, yr.temperature) == ("letterbox_shrink", 1.0)
    img = load_upload(jpeg_with_rotation_tag(), 20 << 20)
    x4 = model_input(img, 320, 320, True, four.pipeline)[0]
    p4 = predict(four, x4)
    logits = four.model(x4).detach()
    assert torch.allclose(torch.tensor(p4), torch.softmax(logits / 0.6033947467803955, 1)[0], atol=1e-6)
    p6 = predict(yr, model_input(img, 896, 128, False)[0])
    assert len(p4) == 4 and abs(sum(p4) - 1) < 1e-5
    assert len(p6) == 6 and abs(sum(p6) - 1) < 1e-5


# ---------------- Grad-CAM and sample gallery ----------------

def test_gradcam_shapes_and_no_side_effects(standins):
    from wheat_app.gradcam import gradcam, overlay
    f4, s4, f6, s6 = standins
    img = load_upload(jpeg_with_rotation_tag(), 20 << 20)
    for key, f, s, (w, h), ex in [("four_class", f4, s4, (320, 320), True), ("yr19_severity", f6, s6, (896, 128), False)]:
        lm = load_model(key, SPEC, f, s)
        x, prev = model_input(img, w, h, ex, lm.pipeline)
        before = predict(lm, x)
        weights_before = {k: v.clone() for k, v in lm.model.state_dict().items()}
        cam = gradcam(lm.model, x, 0)
        assert cam.shape == (h, w) and cam.min() >= 0 and cam.max() <= 1
        assert overlay(prev, cam).size == (w, h)
        assert predict(lm, x) == before  # heatmap must not change scores
        assert all(torch.equal(v, weights_before[k]) for k, v in lm.model.state_dict().items())
        assert all(p.grad is None for p in lm.model.parameters())


def test_sample_manifest_files_exist_and_load():
    manifest = json.loads((APP / "sample_images/manifest.json").read_text())
    assert len(manifest["images"]) == 16
    for item in manifest["images"]:
        data = (APP / "sample_images" / item["file"]).read_bytes()
        load_upload(data, 20 << 20)  # every sample passes the same upload checks
