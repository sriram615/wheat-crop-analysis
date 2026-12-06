"""Unknown-photo check and shift-aware confidence for the four-class v2 model (Notebook 08).

Nothing here changes the model or which class it predicts. It adds:
- an "unfamiliar photo" flag: the photo's 768-number feature vector (output of classifier[1], the
  same layer Notebook 08 used) is far from the training photos; threshold set on validation photos;
- shift-aware scores: softmax(logits / T_shift), with T_shift fitted on photos from datasets the
  model never saw (leave-one-source-out models), plus a "not sure" threshold for those scores.

The statistics file is a NumPy .npz loaded with allow_pickle=False, so it cannot run code. It names
the model checkpoint it was made for, and the app refuses it for any other checkpoint.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import torch

from .models import LoadedModel

METHODS = {"mahalanobis", "knn_cosine", "energy"}


class OODError(RuntimeError):
    pass


@dataclass
class OODCalibration:
    method: str
    threshold: float
    T_shift: float
    not_sure_threshold_shift: float
    knn_k: int
    sha256: str
    means: Optional[np.ndarray] = None
    precision: Optional[np.ndarray] = None
    bank: Optional[np.ndarray] = None

    def score(self, features: np.ndarray, logits: np.ndarray) -> float:
        f = np.asarray(features, dtype=np.float64).reshape(1, -1)
        if self.method == "mahalanobis":
            d = [((f - mu) @ self.precision @ (f - mu).T).item() for mu in self.means]
            return float(np.sqrt(max(min(d), 0.0)))
        if self.method == "knn_cosine":
            q = f / max(np.linalg.norm(f), 1e-12)
            sims = self.bank @ q[0].astype(np.float32)
            k = min(self.knn_k, len(sims))
            return float(1.0 - np.partition(sims, -k)[-k])
        return float(-torch.logsumexp(torch.tensor(logits, dtype=torch.float64), 0))  # energy, T = 1


def load_ood(path: Path, model_sha256: str) -> OODCalibration:
    if not path.is_file():
        raise OODError(f"Unknown-photo statistics not found: {path}")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with np.load(path, allow_pickle=False) as z:
        method = str(z["method"])
        if method not in METHODS:
            raise OODError(f"Unknown method {method!r} in {path.name}.")
        if str(z["model_sha256"]) != model_sha256:
            raise OODError(f"{path.name} was made for a different checkpoint ({str(z['model_sha256'])[:12]}...).")
        cal = OODCalibration(
            method=method, threshold=float(z["threshold"]), T_shift=float(z["T_shift"]),
            not_sure_threshold_shift=float(z["not_sure_threshold_shift"]),
            knn_k=int(z["knn_k"]) if "knn_k" in z else 10, sha256=digest,
        )
        if method == "mahalanobis":
            cal.means = z["means"].astype(np.float64)
            cal.precision = z["precision"].astype(np.float64)
            if cal.means.shape[1] != 768 or cal.precision.shape != (768, 768):
                raise OODError("Unexpected statistics shape.")
        elif method == "knn_cosine":
            bank = z["bank"].astype(np.float32)
            if bank.ndim != 2 or bank.shape[1] != 768:
                raise OODError("Unexpected feature bank shape.")
            cal.bank = bank / np.maximum(np.linalg.norm(bank, axis=1, keepdims=True), 1e-12)
    if not cal.T_shift > 0:
        raise OODError("T_shift must be positive.")
    return cal


@torch.inference_mode()
def logits_and_features(lm: LoadedModel, tensor: torch.Tensor) -> tuple[np.ndarray, np.ndarray]:
    """Raw logits and the classifier[1] output (768 numbers) in one forward pass."""
    store = {}
    h = lm.model.classifier[1].register_forward_hook(lambda _m, _i, out: store.__setitem__("f", out.detach()))
    try:
        logits = lm.model(tensor).float()[0]
    finally:
        h.remove()
    return logits.numpy(), store["f"].float()[0].numpy()


def assess(cal: OODCalibration, logits: np.ndarray, features: np.ndarray, class_names: list[str]) -> dict:
    """Unfamiliar flag, shift-aware scores and the resulting status: 'unfamiliar', 'not_sure' or 'answered'."""
    score = cal.score(features, logits)
    shift = torch.softmax(torch.tensor(logits, dtype=torch.float64) / cal.T_shift, 0).numpy()
    top = int(np.argmax(shift))
    unfamiliar = score > cal.threshold
    not_sure = shift[top] < cal.not_sure_threshold_shift
    return {
        "ood_score": score, "ood_threshold": cal.threshold, "unfamiliar": bool(unfamiliar),
        "shift_probs": shift.tolist(), "shift_top": float(shift[top]), "label": class_names[top],
        "not_sure_shift": bool(not_sure), "not_sure_threshold_shift": cal.not_sure_threshold_shift,
        "status": "unfamiliar" if unfamiliar else ("not_sure" if not_sure else "answered"),
        "T_shift": cal.T_shift, "method": cal.method,
    }
