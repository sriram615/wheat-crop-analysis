"""Crop and rotate helper for the single-photo page.

With no adjustment the original file bytes are scored unchanged, so results match the
notebooks exactly. With an adjustment, the EXIF-oriented photo is rotated and cropped as shown
on screen and re-encoded as lossless PNG with no EXIF tag; both models then score that image
as shown (the YellowRust19 path therefore sees the rotation the user chose).
"""
from __future__ import annotations

import io
from dataclasses import dataclass

from PIL import Image


@dataclass(frozen=True)
class Adjustment:
    rotate: int = 0          # degrees clockwise: 0, 90, 180 or 270
    left: float = 0.0        # share of the width/height removed from each edge, 0 to <0.5
    right: float = 0.0
    top: float = 0.0
    bottom: float = 0.0

    @property
    def is_identity(self) -> bool:
        return self.rotate % 360 == 0 and not any((self.left, self.right, self.top, self.bottom))


def apply(image: Image.Image, adj: Adjustment) -> Image.Image:
    """Rotate clockwise, then crop by edge fractions."""
    if adj.rotate % 360 not in (0, 90, 180, 270):
        raise ValueError("Rotation must be a multiple of 90 degrees.")
    for v in (adj.left, adj.right, adj.top, adj.bottom):
        if not 0 <= v < 0.5:
            raise ValueError("Each crop edge must be between 0 and 0.5.")
    if adj.left + adj.right >= 0.95 or adj.top + adj.bottom >= 0.95:
        raise ValueError("The crop would leave almost nothing of the photo.")
    im = image.convert("RGB")
    turns = {90: Image.Transpose.ROTATE_270, 180: Image.Transpose.ROTATE_180, 270: Image.Transpose.ROTATE_90}
    if adj.rotate % 360:
        im = im.transpose(turns[adj.rotate % 360])  # PIL's ROTATE_270 = 90 degrees clockwise
    w, h = im.size
    box = (round(w * adj.left), round(h * adj.top), round(w * (1 - adj.right)), round(h * (1 - adj.bottom)))
    return im.crop(box) if box != (0, 0, w, h) else im


def to_png_bytes(image: Image.Image) -> bytes:
    buf = io.BytesIO()
    image.save(buf, "PNG")
    return buf.getvalue()


def landscape_rotation(image: Image.Image) -> int:
    """Rotation that makes a portrait photo landscape (for the 896x128 YellowRust19 strip)."""
    w, h = image.size
    return 90 if h > w else 0
