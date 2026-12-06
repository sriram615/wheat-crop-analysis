"""One place that scores an image with both models, used by the single-photo page, batch
scoring, the CSV/ZIP export and the PDF result card. It only calls the existing
preprocessing, predict and decide functions, so every page gives the same numbers.
"""
from __future__ import annotations

import csv
import hashlib
import io
from dataclasses import dataclass, field
from typing import Callable, Optional

import numpy as np
from PIL import Image

from .gradcam import gradcam, overlay
from .models import LoadedModel, decide, predict
from .preprocessing import LoadedImage, UploadError, load_upload, model_input
from .quality import QualityReport, assess
from . import ood as ood_mod


@dataclass
class ImageResult:
    name: str
    sha1: str = ""
    width: int = 0
    height: int = 0
    format: str = ""
    error: Optional[str] = None
    quality: Optional[QualityReport] = None
    four_probs: Optional[list] = None
    decision: Optional[dict] = None
    four_preview: Optional[Image.Image] = None
    four_overlay: Optional[Image.Image] = None
    yr_probs: Optional[list] = None
    yr_top: Optional[str] = None
    yr_preview: Optional[Image.Image] = None
    yr_overlay: Optional[Image.Image] = None
    thumb: Optional[Image.Image] = None
    photo: Optional[Image.Image] = None   # oriented photo, long side <= 1024, for cards
    safety: Optional[dict] = None         # unknown-photo check + shift-aware scores (ood.assess)
    notes: list = field(default_factory=list)
    scan: Optional[object] = None          # leafscan.ScanResult when the whole-photo scan ran


def score_image(name: str, img: LoadedImage, four: Optional[LoadedModel], yr: Optional[LoadedModel] = None,
                heatmaps: bool = False, thumb_px: int = 160, ood=None) -> ImageResult:
    res = ImageResult(name=name, sha1=hashlib.sha1(img.data).hexdigest(), width=img.width, height=img.height,
                      format=img.format)
    res.quality = assess(img.oriented)
    photo = img.oriented.convert("RGB")
    photo.thumbnail((1024, 1024))
    res.photo = photo
    t = photo.copy()
    t.thumbnail((thumb_px, thumb_px))
    res.thumb = t
    if four is not None:
        x4, prev4 = model_input(img, four.width, four.height, four.exif_transpose, four.pipeline)
        res.four_probs = predict(four, x4)
        res.decision = decide(res.four_probs, four.class_names, four.low_confidence_threshold)
        res.four_preview = prev4
        if ood is not None:
            logits, feats = ood_mod.logits_and_features(four, x4)
            res.safety = ood_mod.assess(ood, logits, feats, four.class_names)
        if heatmaps:
            idx = four.class_names.index(res.decision["label"])
            res.four_overlay = overlay(prev4, gradcam(four.model, x4, idx))
    if yr is not None:
        x6, prev6 = model_input(img, yr.width, yr.height, yr.exif_transpose, yr.pipeline)
        res.yr_probs = predict(yr, x6)
        top = int(np.argmax(res.yr_probs))
        res.yr_top = yr.class_names[top]
        res.yr_preview = prev6
        if heatmaps:
            res.yr_overlay = overlay(prev6, gradcam(yr.model, x6, top))
    return res


def score_files(files: list[tuple[str, bytes]], four: Optional[LoadedModel], yr: Optional[LoadedModel],
                max_bytes: int, heatmaps: bool = False,
                progress: Optional[Callable[[int, int, str], None]] = None, ood=None,
                leaf_scan: bool = False) -> list[ImageResult]:
    """Score many files; a bad file gets an error row instead of stopping the batch."""
    out = []
    for i, (name, data) in enumerate(files):
        if progress:
            progress(i, len(files), name)
        try:
            img = load_upload(data, max_bytes)
        except UploadError as exc:
            out.append(ImageResult(name=name, sha1=hashlib.sha1(data).hexdigest(), error=str(exc)))
            continue
        try:
            r = score_image(name, img, four, yr, heatmaps=heatmaps, ood=ood)
            if leaf_scan and four is not None and r.decision:
                from .leafscan import scan
                r.scan = scan(img.oriented, four, r.decision["label"])
                r.scan.photo = None  # don't keep a second large image per photo in memory
            out.append(r)
        except (ValueError, RuntimeError) as exc:  # keep the batch going; report the file
            out.append(ImageResult(name=name, sha1=hashlib.sha1(data).hexdigest(), error=f"Scoring failed: {exc}"))
    if progress:
        progress(len(files), len(files), "")
    return out


def result_row(r: ImageResult, four: Optional[LoadedModel], yr: Optional[LoadedModel]) -> dict:
    """One CSV row. prob_* columns use the same names as scripts/predict_cli.py."""
    row = {"image": r.name, "error": r.error or ""}
    if four is not None:
        if r.decision:
            row.update({
                "predicted": r.decision["label"],
                "predicted_display": four.display_names[r.decision["label"]],
                "not_sure": r.decision["not_sure"],
                "confidence": round(r.decision["top_score"], 6),
            })
            row.update({f"prob_{n}": round(v, 6) for n, v in zip(four.class_names, r.four_probs)})
        else:
            row.update({k: "" for k in ["predicted", "predicted_display", "not_sure", "confidence"]})
            row.update({f"prob_{n}": "" for n in four.class_names})
    s = r.safety
    if s is not None:
        row.update({
            "status": s["status"], "unfamiliar_photo": s["unfamiliar"],
            "unknown_photo_score": round(s["ood_score"], 6), "unknown_photo_threshold": round(s["ood_threshold"], 6),
            "cautious_confidence": round(s["shift_top"], 6),
        })
        row.update({f"cautious_prob_{n}": round(v, 6) for n, v in zip(four.class_names, s["shift_probs"])})
    if yr is not None:
        row["yr19_top"] = r.yr_top or ""
        if r.yr_probs:
            row.update({f"yr19_prob_{n}": round(v, 6) for n, v in zip(yr.class_names, r.yr_probs)})
        else:
            row.update({f"yr19_prob_{n}": "" for n in yr.class_names})
    if r.scan is not None and four is not None:
        row.update({"scan_estimate": four.display_names[r.scan.label], "scan_changed": r.scan.changed,
                    "scan_pieces": r.scan.n_pieces,
                    "scan_strong_yellow_rust": r.scan.strong_counts.get("yellow_rust", 0),
                    "scan_strong_septoria": r.scan.strong_counts.get("septoria", 0)})
    q = r.quality
    row.update({
        "quality_ok": "" if q is None else q.ok,
        "quality_warnings": "" if q is None else "; ".join(q.warnings),
        "blur_score": "" if q is None else round(q.blur_score, 1),
        "brightness": "" if q is None else round(q.brightness, 1),
        "width": r.width or "", "height": r.height or "", "sha1": r.sha1,
    })
    return row


def rows_to_csv(rows: list[dict]) -> bytes:
    if not rows:
        return b""
    fields = list(rows[0])
    for r in rows[1:]:
        fields += [k for k in r if k not in fields]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue().encode("utf-8")


def _safe_stem(name: str, i: int) -> str:
    stem = "".join(c if c.isalnum() or c in "-_." else "_" for c in name.rsplit(".", 1)[0])[:60]
    return f"{i + 1:03d}_{stem or 'image'}"


def status_label(r: ImageResult, four: LoadedModel) -> str:
    """One short label for tables and counts."""
    if r.error or not r.decision:
        return "Error"
    if r.safety is not None:
        if r.safety["status"] == "unfamiliar":
            return "Unfamiliar photo"
        if r.safety["status"] == "not_sure" or r.decision["not_sure"]:
            return "Not sure"
        return four.display_names[_final_label(r)]
    if r.scan is not None and r.scan.changed:
        return four.display_names[r.scan.label]
    return "Not sure" if r.decision["not_sure"] else four.display_names[r.decision["label"]]


def _final_label(r: ImageResult) -> str:
    """The whole-photo scan's label when it ran and changed the estimate, else the normal estimate."""
    return r.scan.label if (r.scan is not None and r.scan.changed) else r.decision["label"]


def build_zip(results: list[ImageResult], four: Optional[LoadedModel], yr: Optional[LoadedModel],
              heatmaps: bool = True, cards: bool = True, readme: str = "") -> bytes:
    """ZIP with results.csv, plus heatmaps/*.png and cards/*.pdf for each scored photo."""
    import zipfile
    from .report import result_card

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("results.csv", rows_to_csv([result_row(r, four, yr) for r in results]))
        if readme:
            z.writestr("README.txt", readme)
        for i, r in enumerate(results):
            if r.error:
                continue
            stem = _safe_stem(r.name, i)
            if heatmaps:
                for tag, im in (("four_class", r.four_overlay), ("yellowrust19", r.yr_overlay)):
                    if im is not None:
                        b = io.BytesIO(); im.save(b, "PNG")
                        z.writestr(f"heatmaps/{stem}_{tag}.png", b.getvalue())
            if cards and r.photo is not None:
                z.writestr(f"cards/{stem}.pdf", result_card(r, r.photo, four, yr))
    return buf.getvalue()
