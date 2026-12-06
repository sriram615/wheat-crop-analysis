"""One-page PDF result card for one scored photo (fpdf2, pure Python).

The card always carries the research-prototype warning, the model's known limits, the model
run ids and the first 12 characters of each checkpoint's SHA-256, so a printed card can be
traced back to the exact weights that produced it.
"""
from __future__ import annotations

import io
from datetime import datetime
from typing import Optional

from fpdf import FPDF
from PIL import Image

from .models import LoadedModel
from .scoring import ImageResult

LIMITS_TEXT = (
    "Limits: research prototype from a university project, not a diagnosis. On test photos from its four "
    "training datasets the four-class model reached accuracy 0.95 to 0.99, but a dataset left out of training "
    "scored 0.50 (Ethiopia) and 0.76 (John Innes Centre), and 35 general web photos scored 0.49, with scores "
    "usually above 0.9 even when wrong. The YellowRust19 category is a host-response label from one Turkish "
    "field site, not a percentage of leaf area diseased. Confirm any suspected disease with an agronomist or "
    "plant pathologist."
)

_SUBS = {"–": "-", "—": "-", "→": "->", "←": "<-", "‘": "'", "’": "'",
         "“": '"', "”": '"', "…": "...", "×": "x"}


def _t(s: str) -> str:
    """Core PDF fonts are Latin-1 only."""
    for a, b in _SUBS.items():
        s = s.replace(a, b)
    return s.encode("latin-1", "replace").decode("latin-1")


def _png(im: Image.Image) -> io.BytesIO:
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "PNG")
    buf.seek(0)
    return buf


def _jpeg(im: Image.Image, long_side: int = 900) -> io.BytesIO:
    """Photos go in as JPEG so a card stays small (about 100-300 KB)."""
    im = im.convert("RGB")
    im.thumbnail((long_side, long_side))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    buf.seek(0)
    return buf


def _bar_rows(pdf: FPDF, names: list[str], probs: list[float], highlight: Optional[str], x: float, w: float):
    order = sorted(range(len(probs)), key=lambda i: -probs[i])
    label_w = 72
    bar_w = w - label_w - 18
    for i in order:
        y = pdf.get_y()
        pdf.set_x(x)
        bold = names[i] == highlight
        size = 9.0
        pdf.set_font("Helvetica", "B" if bold else "", size)
        while pdf.get_string_width(_t(names[i])) > label_w - 1 and size > 6:
            size -= 0.5
            pdf.set_font("Helvetica", "B" if bold else "", size)
        pdf.cell(label_w, 5.5, _t(names[i]))
        pdf.set_font("Helvetica", "B" if bold else "", 9)
        pdf.set_fill_color(225, 225, 225)
        pdf.rect(x + label_w + 1, y + 1.2, bar_w, 3.2, style="F")
        pdf.set_fill_color(46, 125, 50) if bold else pdf.set_fill_color(120, 144, 156)
        if probs[i] > 0:
            pdf.rect(x + label_w + 1, y + 1.2, max(0.3, bar_w * probs[i]), 3.2, style="F")
        pdf.set_xy(x + label_w + 2 + bar_w, y)
        pdf.cell(16, 5.5, f"{probs[i]:.3f}", align="R")
        pdf.ln(5.5)


def result_card(r: ImageResult, original: Image.Image, four: Optional[LoadedModel],
                yr: Optional[LoadedModel] = None, generated: Optional[datetime] = None,
                note: str = "") -> bytes:
    """Return PDF bytes. `original` is the EXIF-oriented photo as shown in the app."""
    generated = generated or datetime.now().astimezone()
    pdf = FPDF(format="A4", unit="mm")
    pdf.set_auto_page_break(True, margin=12)
    pdf.set_margins(14, 12, 14)
    pdf.add_page()
    full_w = pdf.w - 28

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(full_w, 8, "Wheat leaf screening: result card", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(90, 90, 90)
    pdf.cell(full_w, 4.5, _t(f"Photo: {r.name}   |   {r.width}x{r.height} {r.format}   |   "
                             f"Generated {generated.strftime('%d %b %Y %H:%M %Z')}"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(1.5)
    pdf.set_fill_color(255, 243, 205)
    pdf.set_font("Helvetica", "B", 9)
    pdf.multi_cell(full_w, 4.6, _t("Research prototype, not a diagnosis. Read the limits at the bottom of this card."),
                   fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    # images: photo, what the model sees / heatmap
    top = pdf.get_y()
    img_h = 62
    photo = original.convert("RGB")
    pw = img_h * photo.width / photo.height
    if pw > full_w / 2 - 2:
        pw = full_w / 2 - 2
    ph = pw * photo.height / photo.width
    pdf.image(_jpeg(photo), x=14, y=top, w=pw, h=ph)
    right_img = r.four_overlay or r.four_preview
    if right_img is not None:
        pdf.image(_png(right_img), x=14 + full_w / 2 + 2, y=top, w=min(img_h, full_w / 2 - 2), h=min(img_h, full_w / 2 - 2))
    pdf.set_y(top + max(ph, img_h) + 1)
    pdf.set_font("Helvetica", "", 7.5)
    pdf.set_text_color(90, 90, 90)
    cap = ("Right: Grad-CAM heatmap for the reported class (red = most influence; a coarse visual aid, not a lesion map)."
           if r.four_overlay is not None else "Right: the 320x320 image the four-class model sees.")
    pdf.multi_cell(full_w, 3.6, _t("Left: the photo as uploaded. " + cap), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(2)

    # four-class result
    if four is not None and r.decision:
        d, sf = r.decision, r.safety
        closest = four.display_names[d["label"]]
        if sf is not None and sf["status"] == "unfamiliar":
            label, why = "unfamiliar photo (no estimate)", (
                f"This photo looks unlike the photos the model learned from (unknown-photo score {sf['ood_score']:.3f}, "
                f"limit {sf['ood_threshold']:.3f}), so its guess is held back. Closest class: {closest}.")
        elif (sf is not None and sf["status"] == "not_sure") or d["not_sure"]:
            top = sf["shift_top"] if sf is not None else d["top_score"]
            label, why = "not sure", f"No class scored high enough. Closest: {closest} ({top:.3f})."
        else:
            label, why = closest, ""
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(full_w, 7, _t(f"Four-class screen (v2): {label}"), new_x="LMARGIN", new_y="NEXT")
        if why:
            pdf.set_font("Helvetica", "", 9)
            pdf.multi_cell(full_w, 4.4, _t(why), new_x="LMARGIN", new_y="NEXT")
        probs = sf["shift_probs"] if sf is not None else r.four_probs
        if sf is not None:
            pdf.set_font("Helvetica", "I", 8)
            pdf.multi_cell(full_w, 3.8, _t(f"Cautious scores (temperature {sf['T_shift']:.2f}, fitted on datasets the model "
                                           "never saw). The class order is the same as the model's raw ranking."),
                           new_x="LMARGIN", new_y="NEXT")
        _bar_rows(pdf, [four.display_names[n] for n in four.class_names], probs, closest, 14, full_w * 0.85)
        pdf.ln(2)

    # YellowRust19
    if yr is not None and r.yr_probs:
        pdf.set_font("Helvetica", "B", 11)
        pdf.cell(full_w, 6.5, _t(f"YellowRust19 host-response category: {yr.display_names[r.yr_top]}"),
                 new_x="LMARGIN", new_y="NEXT")
        if r.decision and (r.decision["label"] != "yellow_rust" or r.decision["not_sure"]):
            pdf.set_font("Helvetica", "I", 8.5)
            pdf.multi_cell(full_w, 4, _t("The four-class screen did not report yellow rust, so this category is "
                                         "unlikely to be meaningful for this photo."), new_x="LMARGIN", new_y="NEXT")
        _bar_rows(pdf, [yr.display_names[n] for n in yr.class_names], r.yr_probs,
                  yr.display_names[r.yr_top], 14, full_w * 0.85)
        pdf.ln(2)

    # quality
    if r.quality is not None:
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(full_w, 6, "Photo quality check", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 8.5)
        text = ("No problems found." if r.quality.ok else "Warnings: " + "; ".join(r.quality.warnings) + ".")
        pdf.multi_cell(full_w, 4.2, _t(text + " (Rule-of-thumb checks; they do not change the scores.)"),
                       new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)
    if note:
        pdf.set_font("Helvetica", "I", 8.5)
        pdf.multi_cell(full_w, 4.2, _t(note), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)

    # limits + provenance
    pdf.set_font("Helvetica", "", 7.8)
    pdf.set_fill_color(240, 240, 240)
    pdf.multi_cell(full_w, 3.8, _t(LIMITS_TEXT), fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)
    prov = []
    if four is not None:
        prov.append(f"Four-class: {four.run_id}, checkpoint SHA-256 {four.sha256[:12]}..., T={four.temperature:.3f}, "
                    f"'not sure' below {four.low_confidence_threshold}")
    if yr is not None and r.yr_probs:
        prov.append(f"YellowRust19: {yr.run_id}, checkpoint SHA-256 {yr.sha256[:12]}...")
    prov.append(f"Photo SHA-1 {r.sha1[:12]}...")
    pdf.set_text_color(110, 110, 110)
    pdf.set_font("Helvetica", "", 7)
    pdf.multi_cell(full_w, 3.4, _t(" | ".join(prov)), align="L", new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
