"""Checkpoint loading, integrity checks, calibrated inference and the "not sure" rule.

Checkpoints are pickles (torch.save dicts), so they are only unpickled after their
SHA-256 matches the value pinned in inference_spec.json. Both hashes are pinned there:
the four-class v2 hash from Notebook 07's app export, the YellowRust19 hash from its
locked-test record.

Four-class v2 scores are softmax(logits / T) with the validation-fitted temperature T,
and the result is "not sure" when the top score is below the validation-chosen
low-confidence threshold. The v1 0.88 yellow rust rule is gone: it belonged to v1.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import torch
import torch.nn as nn
from torchvision import models


class CheckpointError(RuntimeError):
    pass


def sha256_file(path: Path, chunk: int = 8 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def build_convnext_tiny(num_classes: int) -> nn.Module:
    model = models.convnext_tiny(weights=None)
    model.classifier[2] = nn.Linear(model.classifier[2].in_features, num_classes)
    return model


# A mismatch on these stops loading; any other metadata difference is shown as a warning.
HARD_METADATA_CHECKS = {"config.run_id", "config.classes", "config.image_size", "config.input_width_height",
                        "class_names", "temperature", "low_confidence_threshold"}


def _get(d: dict, dotted: str):
    cur = d
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


@dataclass
class LoadedModel:
    key: str
    model: nn.Module
    class_names: list
    display_names: dict
    width: int
    height: int
    exif_transpose: bool
    sha256: str
    run_id: Optional[str]
    best_epoch: Optional[int]
    warnings: list
    pipeline: str = "letterbox_shrink"
    temperature: float = 1.0
    low_confidence_threshold: Optional[float] = None


def load_model(key: str, spec: dict, path: Path, expected_sha256: Optional[str]) -> LoadedModel:
    """Verify, unpickle and build one model described by spec['models'][key]."""
    m = spec["models"][key]
    if not path.is_file():
        raise CheckpointError(f"Checkpoint not found: {path}")
    digest = sha256_file(path)
    if not expected_sha256:
        raise CheckpointError(
            f"No pinned SHA-256 for the {key} checkpoint, so it will not be unpickled. "
            f"Its SHA-256 is {digest}. The expected hash belongs in inference_spec.json."
        )
    if digest != expected_sha256.lower():
        raise CheckpointError(
            f"SHA-256 mismatch for {path.name}: got {digest}, expected {expected_sha256}. "
            "This is not the checkpoint the reported results came from."
        )

    ckpt = torch.load(path, map_location="cpu", weights_only=False)  # safe: hash verified above
    if not isinstance(ckpt, dict) or "model_state_dict" not in ckpt:
        raise CheckpointError("Checkpoint has no 'model_state_dict'.")
    state = ckpt["model_state_dict"]
    n = len(m["class_names"])
    head = state.get("classifier.2.weight")
    if head is None or list(head.shape) != [n, 768]:
        raise CheckpointError(f"Classifier head shape {None if head is None else list(head.shape)} != [{n}, 768].")

    warnings = []
    for dotted, expected in m["expected_checkpoint_metadata"].items():
        if dotted.startswith("model_state_dict"):
            continue
        actual = _get(ckpt, dotted)
        if actual is None:
            warnings.append(f"Checkpoint has no '{dotted}' field to cross-check.")
        elif actual != expected:
            msg = f"Checkpoint {dotted} = {actual!r}, expected {expected!r}."
            if dotted in HARD_METADATA_CHECKS:
                raise CheckpointError(msg)
            warnings.append(msg)

    model = build_convnext_tiny(n)
    model.load_state_dict(state, strict=True)
    model.eval()
    return LoadedModel(
        key=key, model=model, class_names=list(m["class_names"]), display_names=dict(m["display_names"]),
        width=m["input_width"], height=m["input_height"], exif_transpose=bool(m["exif_transpose"]),
        sha256=digest, run_id=_get(ckpt, "config.run_id"),
        best_epoch=ckpt.get("best_epoch", ckpt.get("selected_epoch")), warnings=warnings,
        pipeline=m.get("preprocessing_pipeline", "letterbox_shrink"),
        temperature=float(m.get("softmax_temperature", 1.0)),
        low_confidence_threshold=m.get("low_confidence_threshold"),
    )


@torch.inference_mode()
def predict(lm: LoadedModel, tensor: torch.Tensor) -> list[float]:
    """Softmax scores in class_names order; logits are divided by the model's temperature (1.0 for YellowRust19)."""
    expected = (1, 3, lm.height, lm.width)
    if tuple(tensor.shape) != expected:
        raise ValueError(f"Input tensor {tuple(tensor.shape)} != {expected}")
    logits = lm.model(tensor).float()
    return torch.softmax(logits / lm.temperature, dim=1)[0].tolist()


def decide(probs: list[float], class_names: list[str], low_confidence_threshold: Optional[float]) -> dict:
    """NB07 decision: argmax of the calibrated scores; "not sure" if the top score is below the threshold."""
    top = max(range(len(probs)), key=probs.__getitem__)
    not_sure = low_confidence_threshold is not None and probs[top] < low_confidence_threshold
    return {"label": class_names[top], "top_score": probs[top], "not_sure": not_sure,
            "threshold": low_confidence_threshold}
