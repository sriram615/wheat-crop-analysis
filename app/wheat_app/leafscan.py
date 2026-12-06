"""Whole-photo leaf scan: score overlapping square pieces of the photo, then combine.

For whole-plant or field photos, where the leaf is small in the frame. Each piece is cut
from the oriented photo (long side <= 1600 px) at two sizes (1/2 and 3/4 of the short
side, 50% overlap), passed through the same v2 cache + LetterboxFit(320) steps as a
normal upload, and scored with the same calibrated four-class model. Nothing is retrained.

Rule (chosen before looking at results per photo, checked on the 39 web photos only):
a disease (yellow rust or Septoria) is reported when at least MIN_PIECES pieces score it
at PIECE_THRESHOLD or more; if both qualify, the one with more such pieces wins (ties:
higher top score). Otherwise the normal whole-photo estimate stands, so close-up leaf
photos keep their usual result unless several pieces clearly show a disease.
On the 35 web photos this moved accuracy from 0.486 to 0.514 (39 photos: 0.538 to 0.564):
a small, informal check, not a benchmark.
"""
from __future__ import annotations

import io
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import torch
from PIL import Image, ImageDraw, ImageOps

from .models import LoadedModel
from .preprocessing import LetterboxFit, _TO_TENSOR, v2_cache_image

SCALES = (0.5, 0.75)
MAX_SIDE = 1600
MAX_PIECES = 40
PIECE_THRESHOLD = 0.70
MIN_PIECES = 2
DISEASES = ("yellow_rust", "septoria")


@dataclass
class ScanResult:
    label: str                 # final class name
    changed: bool              # differs from the normal whole-photo estimate
    reason: str
    n_pieces: int
    strong_counts: dict        # disease -> number of pieces >= PIECE_THRESHOLD
    piece_counts: dict         # class -> number of pieces where it is top
    mean_probs: list
    boxes: list = field(default_factory=list)    # (x0, y0, x1, y1) in the scaled photo
    probs: Optional[np.ndarray] = None
    photo: Optional[Image.Image] = None          # scaled photo the boxes refer to


def piece_boxes(w: int, h: int) -> list[tuple[int, int, int, int]]:
    s = min(w, h)
    boxes = []
    for frac in SCALES:
        side = max(32, int(s * frac))
        step = max(1, side // 2)
        for y in range(0, h - side + 1, step):
            for x in range(0, w - side + 1, step):
                boxes.append((x, y, x + side, y + side))
    if len(boxes) > MAX_PIECES:  # very long panoramas: keep an even spread
        idx = np.linspace(0, len(boxes) - 1, MAX_PIECES).round().astype(int)
        boxes = [boxes[i] for i in idx]
    return boxes


def _piece_tensor(piece: Image.Image) -> torch.Tensor:
    buf = io.BytesIO()
    piece.convert("RGB").save(buf, "JPEG", quality=95)
    return _TO_TENSOR(LetterboxFit(320)(v2_cache_image(buf.getvalue())))


@torch.inference_mode()
def _score(four: LoadedModel, tensors: list, batch: int = 8) -> np.ndarray:
    out = []
    for i in range(0, len(tensors), batch):
        x = torch.stack(tensors[i:i + batch])
        out.append(torch.softmax(four.model(x).float() / four.temperature, dim=1))
    return torch.cat(out).numpy()


def combine(full_label: str, probs: np.ndarray, class_names: list[str]) -> tuple[str, str, dict]:
    strong = {d: int((probs[:, class_names.index(d)] >= PIECE_THRESHOLD).sum()) for d in DISEASES}
    found = [d for d in DISEASES if strong[d] >= MIN_PIECES]
    if not found:
        return full_label, "No disease showed clearly in several pieces, so the whole-photo estimate stands.", strong
    best = max(found, key=lambda d: (strong[d], probs[:, class_names.index(d)].max()))
    return best, (f"{strong[best]} pieces scored {best.replace('_', ' ')} at {PIECE_THRESHOLD:.2f} or more."), strong


def scan(oriented: Image.Image, four: LoadedModel, full_label: str) -> ScanResult:
    photo = oriented.convert("RGB")  # already EXIF-transposed by load_upload
    photo.thumbnail((MAX_SIDE, MAX_SIDE))
    boxes = piece_boxes(*photo.size)
    probs = _score(four, [_piece_tensor(photo.crop(b)) for b in boxes])
    label, reason, strong = combine(full_label, probs, four.class_names)
    counts = {n: int((probs.argmax(1) == i).sum()) for i, n in enumerate(four.class_names)}
    return ScanResult(label=label, changed=label != full_label, reason=reason, n_pieces=len(boxes),
                      strong_counts=strong, piece_counts=counts, mean_probs=probs.mean(0).tolist(),
                      boxes=boxes, probs=probs, photo=photo)


COLOURS = {"healthy": (46, 160, 67), "yellow_rust": (240, 170, 0), "septoria": (200, 40, 40),
           "other_wheat_condition": (120, 120, 120)}


def draw_pieces(sr: ScanResult, class_names: list[str], only_strong: bool = True) -> Image.Image:
    """Photo with the pieces that drove the result outlined in the class colour."""
    im = sr.photo.copy()
    d = ImageDraw.Draw(im)
    lw = max(2, im.width // 250)
    for b, p in zip(sr.boxes, sr.probs):
        top = int(p.argmax())
        name = class_names[top]
        if only_strong and not (name in DISEASES and p[top] >= PIECE_THRESHOLD):
            continue
        d.rectangle(b, outline=COLOURS.get(name, (0, 0, 0)), width=lw)
    return im
