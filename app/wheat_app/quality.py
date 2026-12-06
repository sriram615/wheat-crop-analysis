"""Photo-quality warnings shown before scoring. They never block scoring and never change a score.

The checks are generic photography rules of thumb. Their limits were NOT tuned on any of the
project's test sets (Kaggle, YellowRust19, Ethiopia, John Innes or the web photos), so they
are a reading aid, not a validated filter. Each check runs on a grey copy shrunk so its long
side is 512 px, so the numbers do not depend on the camera's resolution.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from PIL import Image

ANALYSIS_LONG_SIDE = 512

# Rule-of-thumb limits (see module docstring).
BLUR_VARIANCE_MIN = 40.0         # variance of the Laplacian; lower = little fine detail (blur)
DARK_MEAN_MAX = 45.0             # mean grey level 0-255
BRIGHT_MEAN_MIN = 215.0
CONTRAST_STD_MIN = 18.0          # standard deviation of grey levels
CLIPPED_FRACTION_MAX = 0.25      # share of pixels at pure black or pure white
SMALL_LONG_SIDE_MIN = 256        # px; the four-class model enlarges smaller photos to 320
SMALL_SHORT_SIDE_MIN = 64        # px; leaf strips (like YellowRust19's ~900x120) are fine


@dataclass
class QualityReport:
    blur_score: float
    brightness: float
    contrast: float
    clipped_fraction: float
    short_side: int
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.warnings

    def summary(self) -> str:
        return "OK" if self.ok else "; ".join(self.warnings)


def _grey(image: Image.Image) -> np.ndarray:
    im = image.convert("L")
    w, h = im.size
    s = ANALYSIS_LONG_SIDE / max(w, h)
    if s < 1:
        im = im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.Resampling.BILINEAR)
    return np.asarray(im, dtype=np.float32)


def laplacian_variance(grey: np.ndarray) -> float:
    """Variance of the 4-neighbour Laplacian (no OpenCV needed)."""
    if grey.shape[0] < 3 or grey.shape[1] < 3:
        return 0.0
    c = grey[1:-1, 1:-1]
    lap = grey[:-2, 1:-1] + grey[2:, 1:-1] + grey[1:-1, :-2] + grey[1:-1, 2:] - 4 * c
    return float(lap.var())


def assess(image: Image.Image) -> QualityReport:
    """Check an EXIF-oriented image. Returns measurements plus plain-language warnings."""
    g = _grey(image)
    blur = laplacian_variance(g)
    mean, std = float(g.mean()), float(g.std())
    clipped = float(((g <= 2) | (g >= 253)).mean())
    short = min(image.size)
    rep = QualityReport(blur_score=blur, brightness=mean, contrast=std, clipped_fraction=clipped, short_side=short)
    if blur < BLUR_VARIANCE_MIN:
        rep.warnings.append("Looks blurry: hold the phone steady and tap to focus on the leaf")
    if mean < DARK_MEAN_MAX:
        rep.warnings.append("Very dark: take the photo in daylight")
    elif mean > BRIGHT_MEAN_MIN:
        rep.warnings.append("Very bright or washed out: avoid direct sun on the lens or leaf")
    if std < CONTRAST_STD_MIN:
        rep.warnings.append("Very low contrast: the leaf may be hard to see")
    if clipped > CLIPPED_FRACTION_MAX:
        rep.warnings.append("Large areas are pure black or white (over- or under-exposed)")
    if max(image.size) < SMALL_LONG_SIDE_MIN or short < SMALL_SHORT_SIDE_MIN:
        rep.warnings.append(f"Small image ({image.size[0]}x{image.size[1]} px): move closer or use a larger photo")
    return rep
