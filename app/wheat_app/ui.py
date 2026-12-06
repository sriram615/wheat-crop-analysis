"""Streamlit pieces shared by the pages: cached model loading and the model-status sidebar.

Loading lives here (not in a page) so both pages share one cached copy of each model.
"""
from __future__ import annotations

import streamlit as st

from .config import load_config, load_spec
from .models import CheckpointError, load_model
from .ood import OODError, load_ood

SPEC = load_spec()
CFG = load_config()
FOUR = SPEC["models"]["four_class"]
YR = SPEC["models"]["yr19_severity"]

PROTOTYPE_WARNING = (
    "**Research prototype, not a diagnosis.** Results are estimates from models trained on public image "
    "datasets for a university project. They have not been validated in the field or across regions. "
    "Confirm any suspected disease with an agronomist or plant pathologist."
)


@st.cache_resource(show_spinner="Checking and loading the four-class model (first time only)...")
def get_four_class(path: str, sha: str):
    return load_model("four_class", SPEC, CFG.four_class_checkpoint, sha)


@st.cache_resource(show_spinner="Checking and loading the YellowRust19 model (first time only)...")
def get_yr19(path: str):
    return load_model("yr19_severity", SPEC, CFG.yr19_checkpoint, YR["checkpoint_sha256"])


@st.cache_resource(show_spinner="Loading the unknown-photo check (first time only)...")
def get_ood(path: str, model_sha: str):
    return load_ood(CFG.ood_calibration, model_sha)


def ood_or_none(four):
    """The unknown-photo check if its file is installed and matches the loaded model, else (None, reason)."""
    if four is None:
        return None, "the four-class model is not loaded"
    try:
        return get_ood(str(CFG.ood_calibration), four.sha256), None
    except (OODError, OSError, KeyError, ValueError) as exc:
        return None, str(exc)


def try_load(fn, *args):
    try:
        return fn(*args), None
    except (CheckpointError, OSError, ValueError, KeyError) as exc:
        return None, str(exc)


def load_models(run_yr19: bool):
    four, four_err = try_load(get_four_class, str(CFG.four_class_checkpoint), CFG.four_class_sha256)
    yr, yr_err = (try_load(get_yr19, str(CFG.yr19_checkpoint)) if run_yr19 else (None, None))
    return four, four_err, yr, yr_err


def sidebar_status(four, four_err, yr, yr_err, run_yr19: bool, privacy_extra: str = "", ood=None, ood_err=None):
    with st.sidebar:
        st.header("Model status")
        if four:
            st.success(f"Four-class model v2 loaded ({four.run_id}, epoch {four.best_epoch}, "
                       "checkpoint hash matches the notebook export)")
            for w in four.warnings:
                st.caption(f"Note: {w}")
            if ood is not None:
                st.success(f"Unknown-photo check on ({ood.method}, Notebook 08). Cautious scores use T = {ood.T_shift:.2f}.")
            else:
                st.info("Unknown-photo check not installed, so every photo gets an estimate. "
                        f"({ood_err}) Put ood_calibration_v1.npz from Notebook 08 in checkpoints/four_class_v2/.")
        else:
            st.error(f"Four-class model not loaded: {four_err}")
        if run_yr19:
            if yr:
                st.success(f"YellowRust19 model loaded ({yr.run_id}, checkpoint hash matches the locked-test record)")
                for w in yr.warnings:
                    st.caption(f"Note: {w}")
            else:
                st.error(f"YellowRust19 model not loaded: {yr_err}")
        st.header("Privacy")
        st.caption(
            "Images are processed in memory by the computer running this app. They are not saved to disk, "
            "logged or sent anywhere else. If you host the app on a server, images go to that server. "
            "Exception: if you use 'Ask about this result', your questions and a text summary of the result "
            "(estimate, scores, photo-check notes, never the photo) are sent to Groq's AI service." + privacy_extra
        )
