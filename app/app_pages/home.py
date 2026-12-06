"""Home: what the app does, how well the models did, and where to start."""
from __future__ import annotations

import json

import altair as alt
import pandas as pd
import streamlit as st
from PIL import Image, ImageOps

from wheat_app import results as R
from wheat_app.ui import CFG, FOUR, YR

V1_COLOUR, V2_COLOUR, WARN_COLOUR = "#9aa5b1", "#2e7d32", "#c62828"
CLASS_COLOURS = {"Healthy": "#2e7d32", "Yellow rust": "#f9a825", "Septoria": "#6d4c41", "Other": "#78909c"}

st.markdown(
    """
<style>
.hero {padding: 28px 32px; border-radius: 16px; color: #fff;
       background: linear-gradient(120deg, #1b5e20 0%, #33691e 55%, #827717 100%); margin-bottom: 8px;}
.hero h1 {color: #fff; font-size: 2.3rem; margin: 0 0 6px 0; padding: 0;}
.hero p {font-size: 1.05rem; margin: 0 0 4px 0; opacity: .95; max-width: 760px;}
.badge {display: inline-block; background: rgba(255,255,255,.18); border: 1px solid rgba(255,255,255,.4);
        padding: 2px 10px; border-radius: 999px; font-size: .8rem; margin-bottom: 10px;}
.card {border: 1px solid rgba(128,128,128,.25); border-radius: 12px; padding: 14px 16px; min-height: 150px;}
.card h4 {margin: 0 0 4px 0; font-size: 1rem;}
.card p {margin: 0; font-size: .88rem; opacity: .85;}
.step {font-size: .75rem; font-weight: 700; color: #2e7d32; letter-spacing: .04em;}
</style>
""",
    unsafe_allow_html=True,
)

# ---------------- hero ----------------
st.markdown(
    """
<div class="hero">
  <span class="badge">University research prototype</span>
  <h1>Wheat leaf disease screening</h1>
  <p>Upload a photo of a wheat leaf and get an estimate of <b>healthy</b>, <b>yellow (stripe) rust</b>,
  <b>Septoria</b> or <b>another wheat condition</b>, with a heatmap of where the model looked, a photo-quality
  check and a printable result card. Score one leaf or a whole field visit at once.</p>
</div>
""",
    unsafe_allow_html=True,
)

b1, b2, b3 = st.columns([1, 1, 2])
if b1.button("Score one photo", icon=":material/eco:", type="primary", width="stretch"):
    st.switch_page("app_pages/single_photo.py")
if b2.button("Score many photos", icon=":material/grid_view:", width="stretch"):
    st.switch_page("app_pages/batch.py")
b3.caption("Photos are processed in memory on this computer and are not saved. Results are estimates, not a "
           "diagnosis: confirm any suspected disease with an agronomist.")

# ---------------- headline numbers ----------------
st.subheader("At a glance")
k = st.columns(5)
k[0].metric("Classes screened", "4", help="Healthy, yellow rust, Septoria, other wheat condition")
k[1].metric("Training images", f"{R.train_total():,}", help="From 4 public datasets, after removing near-duplicates")
k[2].metric("Accuracy, source test sets", f"{R.MEAN_SOURCE_TESTS['v2_accuracy']:.3f}",
            delta=f"+{R.MEAN_SOURCE_TESTS['v2_accuracy'] - R.MEAN_SOURCE_TESTS['v1_accuracy']:.3f} vs v1",
            help=f"Average of the 4 held-out test sets from the training datasets ({R.MEAN_SOURCE_TESTS['images']:,} images)")
k[3].metric("Accuracy, unseen dataset", f"{R.LEAVE_ONE_OUT[0][2]:.2f} to {R.LEAVE_ONE_OUT[1][2]:.2f}",
            help="A whole dataset left out of training (Ethiopia 0.50, John Innes 0.76)")
web = R.LOCKED_TEST[-1]
k[4].metric("Accuracy, web photos", f"{web[3]:.2f}",
            delta=f"{web[3] - R.MEAN_SOURCE_TESTS['v2_accuracy']:.2f} vs source tests",
            help=f"{web[1]} general web photos; scores were overconfident (ECE {R.WEB_ECE:.2f})")
st.caption("The model is very good on photos like its training data and much weaker on unfamiliar photos. "
           "The dashboard below shows where.")

# ---------------- dashboard ----------------
st.subheader("Results dashboard")
t1, t2, t3, t4 = st.tabs(["v1 vs v2 by test set", "Unseen datasets", "Web photos by class", "Training data"])

with t1:
    df = pd.DataFrame(
        [(name, n, "v1 (Kaggle only)", v1) for name, n, v1, v2, _ in R.LOCKED_TEST]
        + [(name, n, "v2 (final, 4 datasets)", v2) for name, n, v1, v2, _ in R.LOCKED_TEST],
        columns=["Test set", "Images", "Model", "Accuracy"],
    )
    df["Label"] = df["Test set"].str.replace(" (Zenodo)", "") + " (" + df["Images"].map("{:,}".format) + ")"
    order = list(df["Label"].unique())
    base = alt.Chart(df).encode(
        y=alt.Y("Label:N", sort=order, title=None),
        yOffset=alt.YOffset("Model:N"),
        color=alt.Color("Model:N", scale=alt.Scale(range=[V1_COLOUR, V2_COLOUR]), legend=alt.Legend(orient="top", title=None)),
        tooltip=["Test set", "Images", "Model", alt.Tooltip("Accuracy:Q", format=".3f")],
    )
    bars = base.mark_bar(cornerRadiusEnd=3).encode(x=alt.X("Accuracy:Q", scale=alt.Scale(domain=[0, 1]), title="Accuracy"))
    text = base.mark_text(align="left", dx=4, fontSize=11).encode(x="Accuracy:Q", text=alt.Text("Accuracy:Q", format=".2f"))
    st.altair_chart((bars + text).properties(height=340), width="stretch")
    st.caption("Locked test sets, the same images for both models. v1 was trained on Kaggle only, so it failed on the "
               "other datasets; v2 learned from all four. Web photos were never used in training or tuning.")

with t2:
    lo = pd.DataFrame(
        [(f"{n} (seen in training)", acc_seen, "Seen") for n, acc_seen in [("Ethiopia", 0.988), ("John Innes (Zenodo)", 0.973)]]
        + [(f"{n} (left out of training)", a, "Never seen") for n, _, a in R.LEAVE_ONE_OUT],
        columns=["Case", "Accuracy", "Kind"],
    )
    ch = alt.Chart(lo).mark_bar(cornerRadiusEnd=3).encode(
        y=alt.Y("Case:N", sort=None, title=None),
        x=alt.X("Accuracy:Q", scale=alt.Scale(domain=[0, 1])),
        color=alt.Color("Kind:N", scale=alt.Scale(domain=["Seen", "Never seen"], range=[V2_COLOUR, WARN_COLOUR]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=["Case", alt.Tooltip("Accuracy:Q", format=".3f")],
    )
    st.altair_chart((ch + ch.mark_text(align="left", dx=4).encode(text=alt.Text("Accuracy:Q", format=".2f")))
                    .properties(height=220), width="stretch")
    st.caption("Leave-one-source-out: the model was retrained without one dataset and tested on it. This is the best "
               "guide to how it would do on photos from a new farm or camera.")

with t3:
    wb = pd.DataFrame(R.WEB_BY_CLASS, columns=["Class", "Correct", "Photos", "What went wrong"])
    wb["Share correct"] = wb["Correct"] / wb["Photos"]
    st.dataframe(
        wb[["Class", "Correct", "Photos", "Share correct", "What went wrong"]], hide_index=True, width="stretch",
        column_config={"Share correct": st.column_config.ProgressColumn(min_value=0.0, max_value=1.0, format="%.2f")},
    )
    st.caption(f"35 Creative Commons and public-domain web photos. Overall accuracy {web[3]:.2f}; the model usually scored "
               "above 0.9 even when wrong, so a high score is not proof.")

with t4:
    rows = [(src, cls, n) for src, cs in R.TRAIN_COUNTS.items() for cls, n in cs.items() if n]
    tc = pd.DataFrame(rows, columns=["Dataset", "Class", "Images"])
    ch = alt.Chart(tc).mark_bar().encode(
        y=alt.Y("Dataset:N", sort="-x", title=None),
        x=alt.X("sum(Images):Q", title="Training images"),
        color=alt.Color("Class:N", scale=alt.Scale(domain=list(CLASS_COLOURS), range=list(CLASS_COLOURS.values())),
                        legend=alt.Legend(orient="top", title=None)),
        order=alt.Order("Class:N"),
        tooltip=["Dataset", "Class", "Images"],
    )
    st.altair_chart(ch.properties(height=220), width="stretch")
    st.caption("Training images per dataset and class. Sampling was balanced across datasets during training so Kaggle's "
               "size did not dominate.")

# ---------------- how it works ----------------
st.subheader("How it works")
steps = [
    ("1 · UPLOAD", "Your photo", "One leaf, in focus, in daylight. JPEG or PNG up to 20 MB."),
    ("2 · CHECK", "Photo quality", "Warns about blur, dark or washed-out photos and tiny images. Never changes a score."),
    ("3 · SCORE", "ConvNeXt-Tiny v2", "Resized to 320 px and scored; temperature-calibrated, says 'not sure' below 0.30."),
    ("4 · EXPLAIN", "Heatmap + card", "Grad-CAM shows where the model looked. Download a one-page PDF or a batch CSV/ZIP."),
]
for col, (n, title, text) in zip(st.columns(4), steps):
    col.markdown(f"<div class='card'><div class='step'>{n}</div><h4>{title}</h4><p>{text}</p></div>", unsafe_allow_html=True)
st.caption(f"Optional second model: the YellowRust19 host-response category (Immune to S), trained on one Turkish field "
           f"site; accuracy {R.YR19_TEST['accuracy']:.3f} and macro-F1 {R.YR19_TEST['macro_f1']:.3f} on its {R.YR19_TEST['images']} "
           "test images. It describes how the plant reacts to rust, not how much of the leaf is diseased.")

# ---------------- try a sample ----------------
st.subheader("Try a sample leaf")


@st.cache_data
def _samples(folder: str):
    m = CFG.sample_images_dir / "manifest.json"
    if not m.is_file():
        return []
    return [i for i in json.loads(m.read_text())["images"] if (CFG.sample_images_dir / i["file"]).is_file()]


@st.cache_data
def _tile(path: str):
    with Image.open(path) as im:
        return ImageOps.fit(ImageOps.exif_transpose(im).convert("RGB"), (260, 260))


def _open_sample(item):
    st.session_state.sample = item
    st.session_state.uploader_key = st.session_state.get("uploader_key", 0) + 1
    if item["group"] == "yellowrust19":
        st.session_state.run_yr19 = True
    st.session_state._go_single = True


picks, seen = [], set()
for item in _samples(str(CFG.sample_images_dir)):
    if item["group"] == "kaggle_four_class" and item["dataset_label"] not in seen and len(picks) < 5:
        seen.add(item["dataset_label"])
        picks.append(item)
if picks:
    for col, item in zip(st.columns(len(picks)), picks):
        with col:
            st.image(_tile(str(CFG.sample_images_dir / item["file"])), width="stretch")
            st.button(f"Score: {item['dataset_label']}", key=f"home_{item['file']}", on_click=_open_sample,
                      args=(item,), width="stretch")
    st.caption("Held-out test images from the Kaggle dataset; the button shows each image's dataset label. More samples, "
               "including YellowRust19 leaf strips, are on the Score one photo page.")
if st.session_state.pop("_go_single", False):
    st.switch_page("app_pages/single_photo.py")

# ---------------- limits + data ----------------
c1, c2 = st.columns(2)
with c1:
    st.subheader("Honest limits")
    st.markdown(
        f"""
- Not a diagnosis, and not validated in the field or across regions.
- Much weaker on unfamiliar photos: {R.LEAVE_ONE_OUT[0][2]:.2f} to {R.LEAVE_ONE_OUT[1][2]:.2f} on an unseen dataset, {web[3]:.2f} on web photos.
- Overconfident on unfamiliar photos (web ECE {R.WEB_ECE:.2f}), so the "not sure" rule rarely fires.
- Septoria on web photos is the weakest case (1 of 9 found).
- Heatmaps are a coarse visual aid, not lesion maps.
- No early or presymptomatic detection is claimed.
"""
    )
with c2:
    st.subheader("Data and credits")
    st.markdown("\n".join(f"- **{name}**: {src}. Licence: {lic}." for name, src, lic in R.DATASETS))
    st.caption("Licences are set by each dataset's authors. Model weights are not published: two datasets need the "
               "authors' written permission first.")

st.divider()
st.caption(f"Four-class model `{FOUR['run_id']}` (checkpoint SHA-256 `{FOUR['checkpoint_sha256'][:12]}…`, T = "
           f"{FOUR['softmax_temperature']:.3f}) · YellowRust19 model `{YR['run_id']}` · Results from Notebook 07, 6 Dec 2026.")
