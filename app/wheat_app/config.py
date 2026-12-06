"""Where the app finds its checkpoints.

Nothing here points at Google Colab or a Drive mount. Paths come from, in order:
1. environment variables (WHEAT_FOUR_CLASS_CHECKPOINT, WHEAT_YR19_CHECKPOINT,
   WHEAT_SAMPLE_IMAGES_DIR, WHEAT_APP_CONFIG)
2. app_config.json next to the app (copy app_config.example.json)
3. defaults under ./checkpoints inside the app folder
Relative paths are resolved against the app folder. Checkpoint hashes are pinned in
inference_spec.json and cannot be overridden from config.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
SPEC_PATH = Path(__file__).resolve().parent / "inference_spec.json"

DEFAULTS = {
    "four_class_checkpoint": "checkpoints/four_class_v2/model_v2.pt",
    "yr19_checkpoint": "checkpoints/yellowrust19/best_macro_f1.pt",
    # Unknown-photo statistics and shift-aware temperature from Notebook 08 (optional).
    "ood_calibration": "checkpoints/four_class_v2/ood_calibration_v1.npz",
    # Folder with manifest.json and the demo sample images (optional).
    "sample_images_dir": "sample_images",
    # Max upload size in megabytes (also set in .streamlit/config.toml).
    "max_upload_mb": 20,
}

ENV_KEYS = {
    "four_class_checkpoint": "WHEAT_FOUR_CLASS_CHECKPOINT",
    "yr19_checkpoint": "WHEAT_YR19_CHECKPOINT",
    "ood_calibration": "WHEAT_OOD_CALIBRATION",
    "sample_images_dir": "WHEAT_SAMPLE_IMAGES_DIR",
}


@dataclass(frozen=True)
class AppConfig:
    four_class_checkpoint: Path
    yr19_checkpoint: Path
    four_class_sha256: str
    max_upload_mb: int
    sample_images_dir: Path
    ood_calibration: Path


def _resolve(p: str) -> Path:
    path = Path(os.path.expanduser(p))
    return path if path.is_absolute() else (APP_DIR / path).resolve()


def load_spec() -> dict:
    return json.loads(SPEC_PATH.read_text())


def load_config() -> AppConfig:
    values = dict(DEFAULTS)
    cfg_file = Path(os.environ.get("WHEAT_APP_CONFIG", APP_DIR / "app_config.json"))
    if cfg_file.is_file():
        values.update({k: v for k, v in json.loads(cfg_file.read_text()).items() if k in DEFAULTS})
    for key, env in ENV_KEYS.items():
        if os.environ.get(env):
            values[key] = os.environ[env]
    sha = load_spec()["models"]["four_class"]["checkpoint_sha256"]  # from NB07's app export
    return AppConfig(
        four_class_checkpoint=_resolve(values["four_class_checkpoint"]),
        yr19_checkpoint=_resolve(values["yr19_checkpoint"]),
        four_class_sha256=sha.lower().strip(),
        max_upload_mb=int(values["max_upload_mb"]),
        sample_images_dir=_resolve(values["sample_images_dir"]),
        ood_calibration=_resolve(values["ood_calibration"]),
    )
