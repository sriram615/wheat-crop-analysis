"""Grad-CAM heatmaps for the ConvNeXt-Tiny models (no retraining, no weight changes).

Uses the output of the last feature stage (model.features[-1]): a 7x7 grid for the 224x224
four-class input and a 28x4 grid for the 896x128 YellowRust19 input. The map is coarse: it shows
which parts of the image pushed the chosen class score up, not where lesions are.
"""
from __future__ import annotations

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image


def gradcam(model: torch.nn.Module, tensor: torch.Tensor, class_index: int) -> np.ndarray:
    """Return a HxW map in [0, 1] at the model's input size."""
    store = {}
    layer = model.features[-1]

    def fwd_hook(_m, _inp, out):
        store["act"] = out
        out.register_hook(lambda g: store.__setitem__("grad", g))

    handle = layer.register_forward_hook(fwd_hook)
    try:
        with torch.enable_grad():
            x = tensor.clone().requires_grad_(False)
            logits = model(x)
            model.zero_grad(set_to_none=True)
            logits[0, class_index].backward()
    finally:
        handle.remove()
    act, grad = store["act"].detach(), store["grad"].detach()
    weights = grad.mean(dim=(2, 3), keepdim=True)
    cam = F.relu((weights * act).sum(dim=1, keepdim=True))
    cam = F.interpolate(cam, size=tensor.shape[-2:], mode="bilinear", align_corners=False)[0, 0]
    cam = cam - cam.min()
    peak = cam.max()
    cam = cam / peak if peak > 0 else cam
    model.zero_grad(set_to_none=True)
    return cam.numpy()


def _jet(v: np.ndarray) -> np.ndarray:
    """Simple blue-to-red colour map, values in [0, 1] -> uint8 RGB."""
    r = np.clip(1.5 - np.abs(4 * v - 3), 0, 1)
    g = np.clip(1.5 - np.abs(4 * v - 2), 0, 1)
    b = np.clip(1.5 - np.abs(4 * v - 1), 0, 1)
    return (np.stack([r, g, b], axis=-1) * 255).astype(np.uint8)


def overlay(preview: Image.Image, cam: np.ndarray, alpha: float = 0.45) -> Image.Image:
    """Blend the heatmap over the letterboxed image the model actually saw."""
    base = np.asarray(preview.convert("RGB"), dtype=np.float32)
    heat = _jet(cam).astype(np.float32)
    a = alpha * cam[..., None] ** 0.5  # fade low-importance areas so the leaf stays visible
    out = base * (1 - a) + heat * a
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))
