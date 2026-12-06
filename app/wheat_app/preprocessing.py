"""Upload checks and the exact eval preprocessing used in the notebooks.

Four-class model v2 (Notebook 07), pipeline "v2_cache_fit":
  1. the notebook's image-cache step, done in memory: open the file, JPEG draft
     decode to >= 2048 px, EXIF transpose, RGB, shrink with LANCZOS so the long side
     is <= 1024 and the short side <= 512, save as JPEG quality 95 and decode again;
  2. LetterboxFit(320): scale so the long side is exactly 320 (enlarge or shrink,
     BICUBIC), centre on a 320x320 canvas filled with PAD_RGB;
  3. ToTensor, ImageNet Normalize.
YellowRust19 model (Notebooks 03/04), pipeline "letterbox_shrink": RGB (no EXIF
transpose) -> thumbnail() with LANCZOS (shrinks only) -> centred on an 896x128
PAD_RGB canvas -> ToTensor, ImageNet Normalize.
"""
from __future__ import annotations

import io
from dataclasses import dataclass

import torch
from PIL import Image, ImageOps, UnidentifiedImageError
from torchvision import transforms

MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]
PAD_RGB = tuple(int(round(x * 255)) for x in MEAN)  # (124, 116, 104)

ALLOWED_FORMATS = {"JPEG", "PNG"}
MIN_SIDE_PX = 32
MAX_PIXELS = 50_000_000  # refuse decompression bombs well before PIL's own limit


class UploadError(ValueError):
    """The uploaded file cannot be used; the message is safe to show the user."""


@dataclass
class LoadedImage:
    data: bytes             # original file bytes (the v2 cache step re-opens them)
    raw: Image.Image        # as decoded, no EXIF transpose (YellowRust19 path)
    oriented: Image.Image   # EXIF-transposed (four-class path and display)
    format: str
    width: int
    height: int


def load_upload(data: bytes, max_bytes: int) -> LoadedImage:
    if not data:
        raise UploadError("The file is empty.")
    if len(data) > max_bytes:
        raise UploadError(f"The file is larger than {max_bytes // (1024 * 1024)} MB.")
    try:
        with Image.open(io.BytesIO(data)) as probe:
            fmt = probe.format
            w, h = probe.size
            if fmt not in ALLOWED_FORMATS:
                raise UploadError("Only JPEG and PNG images are supported.")
            if w * h > MAX_PIXELS:
                raise UploadError("The image has too many pixels (limit 50 megapixels).")
            probe.verify()  # catches truncated / corrupt files
        img = Image.open(io.BytesIO(data))
        img.load()
    except UploadError:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise UploadError("The file could not be read as an image (it may be corrupt).") from exc
    if min(w, h) < MIN_SIDE_PX:
        raise UploadError(f"The image is too small (each side must be at least {MIN_SIDE_PX} px).")
    oriented = ImageOps.exif_transpose(img)
    return LoadedImage(data=data, raw=img, oriented=oriented, format=fmt, width=w, height=h)


class Letterbox:
    """Same behaviour as Letterbox (NB06) and PreserveLeafAspect (NB03/NB04)."""

    def __init__(self, width: int, height: int, fill=PAD_RGB):
        self.width, self.height, self.fill = width, height, fill

    def __call__(self, image: Image.Image) -> Image.Image:
        image = image.convert("RGB")
        image.thumbnail((self.width, self.height), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (self.width, self.height), self.fill)
        canvas.paste(image, ((self.width - image.width) // 2, (self.height - image.height) // 2))
        return canvas


class LetterboxFit:
    """NB07 LetterboxFit: scale the whole image so its longer side equals `size` (up or down), pad to a square."""

    def __init__(self, size: int, fill=PAD_RGB):
        self.size, self.fill = size, fill

    def __call__(self, im: Image.Image) -> Image.Image:
        im = im.convert("RGB")
        w, h = im.size
        s = self.size / max(w, h)
        im = im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.Resampling.BICUBIC)
        canvas = Image.new("RGB", (self.size, self.size), self.fill)
        canvas.paste(im, ((self.size - im.width) // 2, (self.size - im.height) // 2))
        return canvas


CACHE_MAX_LONG, CACHE_MAX_SHORT, CACHE_JPEG_QUALITY = 1024, 512, 95


def v2_cache_image(data: bytes, max_long: int = CACHE_MAX_LONG, max_short: int = CACHE_MAX_SHORT,
                   quality: int = CACHE_JPEG_QUALITY) -> Image.Image:
    """In-memory copy of NB07's cache_one(): every v2 training, validation and test image went through it."""
    with Image.open(io.BytesIO(data)) as im:
        if im.format == "JPEG":
            im.draft("RGB", (max_long * 2, max_long * 2))
        im = ImageOps.exif_transpose(im).convert("RGB")
        w, h = im.size
        s = min(1.0, max_long / max(w, h), max_short / min(w, h))
        if s < 1:
            im = im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=quality)
    out = Image.open(io.BytesIO(buf.getvalue()))
    out.load()
    return out.convert("RGB")


_TO_TENSOR = transforms.Compose([transforms.ToTensor(), transforms.Normalize(MEAN, STD)])


def eval_transform(width: int, height: int, pipeline: str = "letterbox_shrink"):
    box = LetterboxFit(width) if pipeline == "v2_cache_fit" else Letterbox(width, height)
    return transforms.Compose([box, transforms.ToTensor(), transforms.Normalize(MEAN, STD)])


def model_input(img: LoadedImage, width: int, height: int, exif_transpose: bool,
                pipeline: str = "letterbox_shrink") -> tuple[torch.Tensor, Image.Image]:
    """Return (batched tensor, letterboxed PIL preview the model actually sees) for one model."""
    if pipeline == "v2_cache_fit":
        if width != height or not exif_transpose:
            raise ValueError("The v2 pipeline expects a square input with EXIF rotation.")
        preview = LetterboxFit(width)(v2_cache_image(img.data))
    elif pipeline == "letterbox_shrink":
        src = img.oriented if exif_transpose else img.raw
        preview = Letterbox(width, height)(src.convert("RGB"))  # convert() makes a copy; originals stay intact
    else:
        raise ValueError(f"Unknown preprocessing pipeline {pipeline!r}")
    return _TO_TENSOR(preview).unsqueeze(0), preview
