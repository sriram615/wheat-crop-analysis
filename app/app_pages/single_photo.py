"""Score one photo: four-class screen, optional YellowRust19 category, heatmaps, photo-quality
check, crop/rotate helper and a downloadable PDF result card.

Uploaded images are processed in memory on the machine running this app and are not saved.
"""
from __future__ import annotations

import hashlib
import json

import pandas as pd
import streamlit as st
from PIL import Image, ImageOps

from wheat_app.adjust import Adjustment, apply, landscape_rotation, to_png_bytes
from wheat_app.gradcam import gradcam, overlay
from wheat_app.preprocessing import UploadError, load_upload, model_input
from wheat_app.report import result_card
from wheat_app.scoring import score_image
from wheat_app import chat, leafscan
from wheat_app.ui import CFG, FOUR, PROTOTYPE_WARNING, YR, load_models, ood_or_none, sidebar_status

GRADCAM_NOTE = (
    "Grad-CAM highlights the parts of the image that most raised the score for the chosen class. "
    "It is a coarse visual aid (a {grid} grid stretched over the image), not a map of lesions, and it "
    "has not been checked against expert annotations. Grey bars are padding added to keep the leaf's shape."
)


@st.cache_data
def get_samples(folder: str) -> list[dict]:
    manifest = CFG.sample_images_dir / "manifest.json"
    if not manifest.is_file():
        return []
    items = json.loads(manifest.read_text())["images"]
    return [i for i in items if (CFG.sample_images_dir / i["file"]).is_file()]


@st.cache_data
def thumbnail(path: str, wide: bool) -> Image.Image:
    """Same-size tiles so the gallery lines up: square crops, or padded strips for YellowRust19."""
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        if wide:
            return ImageOps.pad(im, (900, 130), color=(40, 40, 40))
        return ImageOps.fit(im, (300, 300))


def score_table(names, display, probs):
    df = pd.DataFrame({"Class": [display[n] for n in names], "Score": probs})
    return df.sort_values("Score", ascending=False).reset_index(drop=True)


def show_scores(df):
    st.dataframe(
        df, hide_index=True, width="stretch",
        column_config={"Score": st.column_config.ProgressColumn("Model score", min_value=0.0, max_value=1.0, format="%.3f")},
    )


def show_heatmap(lm, tensor, preview, default_label, key, default_overlay=None):
    names = lm.class_names
    labels = [lm.display_names[n] for n in names]
    choice = st.selectbox("Explain the score for", labels, index=names.index(default_label), key=key)
    idx = labels.index(choice)
    if default_overlay is not None and names[idx] == default_label:
        shown = default_overlay  # already computed for the PDF card
    else:
        with st.spinner("Computing heatmap..."):
            shown = overlay(preview, gradcam(lm.model, tensor, idx))
    square = lm.width == lm.height
    c1, c2, _ = st.columns([1, 1, 1]) if square else (*st.columns(2), None)
    c1.image(preview, caption=f"What the model sees ({lm.width}x{lm.height})", width="stretch")
    c2.image(shown, caption=f"Grad-CAM for '{choice}' (red = most influence)", width="stretch")
    grid = f"{lm.width // 32}x{lm.height // 32}"  # ConvNeXt's last stage is 1/32 of the input
    st.caption(GRADCAM_NOTE.format(grid=grid))


def pick_sample(item):
    st.session_state.sample = item
    st.session_state.uploader_key = st.session_state.get("uploader_key", 0) + 1  # clears any upload
    if item["group"] == "yellowrust19":
        st.session_state.run_yr19 = True


# Typical appearance for each YellowRust19 category (standard stripe rust host-response scale used to
# label the dataset). Shown as a reading aid; the model was never trained on these descriptions.
SCALE = [
    ("Immune", "No infection", "No visible rust.", "#2e7d32"),
    ("R", "Resistant", "Small dead or pale flecks; few or no pustules.", "#689f38"),
    ("MR", "Moderately resistant", "Small pustules ringed by dead tissue.", "#afb42b"),
    ("MR-MS", "Intermediate", "A mix of MR and MS reactions on the leaf.", "#f9a825"),
    ("MS", "Moderately susceptible", "Medium pustules with yellowing; little dead tissue.", "#ef6c00"),
    ("S", "Susceptible", "Large, abundant pustules; no dead tissue around them.", "#c62828"),
]


def show_scale_guide(top_name: str, scores: dict):
    """Six-step Immune-to-S strip with the model's top category highlighted."""
    boxes = []
    for code, name, desc, colour in SCALE:
        on = code == top_name
        boxes.append(
            f"<div style='flex:1;min-width:0;border-radius:8px;padding:8px 8px 10px;"
            f"background:{colour}{'' if on else '22'};color:{'#fff' if on else '#222'};"
            f"border:{'3px solid #111' if on else '1px solid ' + colour + '66'};'>"
            f"<div style='font-weight:700;font-size:1.05rem'>{code}</div>"
            f"<div style='font-size:.78rem;font-weight:600;margin-bottom:4px'>{name}</div>"
            f"<div style='font-size:.74rem;line-height:1.25'>{desc}</div>"
            f"<div style='font-size:.74rem;margin-top:6px;opacity:.9'>score {scores[code]:.3f}"
            f"{' &#9664; top' if on else ''}</div></div>"
        )
    st.markdown(
        "<div style='display:flex;gap:6px;align-items:stretch;margin:4px 0 2px'>" + "".join(boxes) + "</div>"
        "<div style='display:flex;justify-content:space-between;font-size:.75rem;color:#666;margin-bottom:8px'>"
        "<span>&#8592; more resistant</span><span>more susceptible &#8594;</span></div>",
        unsafe_allow_html=True,
    )
    st.caption(
        "Scale guide: typical appearance of each category in the standard stripe rust host-response scale used "
        "to label YellowRust19. It describes how a plant reacts to the rust, not how much of the leaf is diseased."
    )
    examples = [i for i in get_samples(str(CFG.sample_images_dir)) if i["group"] == "yellowrust19"]
    if examples:
        with st.expander("Dataset example of each category"):
            for item in examples:
                st.image(thumbnail(str(CFG.sample_images_dir / item["file"]), True),
                         caption=f"Labelled {item['dataset_label'].split()[-1]} in YellowRust19", width="stretch")


def clear_sample():
    st.session_state.sample = None


# ---------------- header ----------------
st.title("Score one photo")
st.warning(PROTOTYPE_WARNING)

# ---------------- sidebar ----------------
with st.sidebar:
    st.header("Options")
    run_yr19 = st.checkbox(
        "Also estimate the YellowRust19 host-response category",
        key="run_yr19",
        help="A separate six-category model trained only on the YellowRust19 dataset (Türkiye). Not a disease percentage.",
    )
    if run_yr19:
        st.caption(
            "For this model the leaf should run left to right (the model takes a wide 896x128 strip). Use "
            "'Crop or rotate the photo' below the image if it does not. The model was trained without phone "
            "rotation correction, so unadjusted photos are not rotated for it either."
        )
    show_cam = st.checkbox("Show heatmaps (Grad-CAM)", value=True, key="show_cam",
                           help="Shows which image regions most influenced each model's score.")
    leaf_scan = st.checkbox(
        "Scan the whole photo for leaves", value=False, key="leaf_scan",
        help="For whole-plant or field photos: scores overlapping pieces of the photo and reports a disease if "
             "several pieces clearly show it. Adds a few seconds. Close-up leaf photos usually keep their result.")

four_model, four_err, yr_model, yr_err = load_models(run_yr19)
ood, ood_err = ood_or_none(four_model)
sidebar_status(four_model, four_err, yr_model, yr_err, run_yr19, ood=ood, ood_err=ood_err)

# ---------------- input: upload or sample ----------------
upload = st.file_uploader(
    "Upload a photo of a single wheat leaf (JPEG or PNG)", type=["jpg", "jpeg", "png"],
    key=f"uploader_{st.session_state.get('uploader_key', 0)}", on_change=clear_sample,
)

samples = get_samples(str(CFG.sample_images_dir))
if samples:
    with st.expander("No photo to hand? Try a sample leaf", expanded=upload is None and not st.session_state.get("sample")):
        st.caption(
            "Held-out test images from the project's own splits, never used for training. "
            "The button shows each image's dataset label. Picking a YellowRust19 leaf strip also turns on that model."
        )
        tabs = st.tabs(["Four-class dataset (Kaggle)", "YellowRust19 dataset"])
        for tab, group in zip(tabs, ["kaggle_four_class", "yellowrust19"]):
            items = [i for i in samples if i["group"] == group]
            per_row = 5 if group == "kaggle_four_class" else 3
            with tab:
                for start in range(0, len(items), per_row):
                    cols = st.columns(per_row)
                    for col, item in zip(cols, items[start:start + per_row]):
                        with col:
                            st.image(thumbnail(str(CFG.sample_images_dir / item["file"]), group == "yellowrust19"),
                                     width="stretch")
                            st.button(item["dataset_label"], key=f"pick_{item['file']}", on_click=pick_sample,
                                      args=(item,), width="stretch")

source_bytes, source_name, sample = None, None, None
if upload is not None:
    source_bytes, source_name = upload.getvalue(), "Your upload"
elif st.session_state.get("sample"):
    sample = st.session_state.sample
    source_bytes = (CFG.sample_images_dir / sample["file"]).read_bytes()
    source_name = f"Sample, dataset label: {sample['dataset_label']}"

if source_bytes is None:
    st.info(
        "Tips: one leaf, in focus, filling most of the frame, in daylight. The four-class model was trained on four "
        "public datasets (Kaggle wheat-plant-diseases, YellowRust19 from Türkiye, an Ethiopian set and a UK John Innes "
        "Centre set) and works best on similar close-up leaf photos. Accuracy on general web photos was much lower (about half)."
    )
else:
    try:
        img = load_upload(source_bytes, CFG.max_upload_mb * 1024 * 1024)
    except UploadError as exc:
        st.error(str(exc))
        st.stop()

    img_key = hashlib.sha1(source_bytes).hexdigest()[:12]  # resets per-image widgets for each new image

    # ---- crop / rotate helper (no change = original bytes, so scores match the notebooks exactly) ----
    with st.expander("Crop or rotate the photo", expanded=False):
        st.caption(
            "Crop to the leaf and rotate it so it runs left to right. The adjusted image is what both models score. "
            "With no adjustment the original file is scored unchanged."
        )
        rk = f"rot_{img_key}"
        b1, b2, b3 = st.columns(3)
        if b1.button("Make the leaf horizontal", key=f"horiz_{img_key}",
                     help="Turns a portrait photo 90 degrees clockwise (for the YellowRust19 strip)."):
            st.session_state[rk] = landscape_rotation(img.oriented)
        if b2.button("Reset", key=f"reset_{img_key}"):
            st.session_state[rk] = 0
            for edge in ("l", "r", "t", "b"):
                st.session_state[f"crop{edge}_{img_key}"] = 0
        rotate = st.radio("Rotate clockwise", [0, 90, 180, 270], horizontal=True, key=rk,
                          format_func=lambda d: f"{d}\u00b0")
        c1, c2, c3, c4 = st.columns(4)
        crop = [c.slider(lbl, 0, 45, key=f"crop{k}_{img_key}", format="%d%%")
                for c, lbl, k in zip((c1, c2, c3, c4), ("Trim left", "Trim right", "Trim top", "Trim bottom"),
                                     ("l", "r", "t", "b"))]
    adj = Adjustment(rotate=rotate, left=crop[0] / 100, right=crop[1] / 100, top=crop[2] / 100, bottom=crop[3] / 100)
    adjusted = not adj.is_identity
    if adjusted:
        try:
            img = load_upload(to_png_bytes(apply(img.oriented, adj)), CFG.max_upload_mb * 1024 * 1024)
        except (ValueError, UploadError) as exc:
            st.error(f"That adjustment cannot be used: {exc}")
            st.stop()
        source_name += " (cropped/rotated)"

    # ---- score once per image + settings; reused by the page and the PDF card ----
    cache = st.session_state.setdefault("_scored", {})
    ck = (img_key, adj, bool(yr_model), bool(show_cam), bool(four_model), ood.sha256 if ood else None)
    if ck not in cache:
        with st.spinner("Scoring..."):
            cache.clear()  # keep only the current image in memory
            cache[ck] = score_image(source_name, img, four_model, yr_model, heatmaps=show_cam, ood=ood)
    res = cache[ck]

    decision = None
    left, right = st.columns([1, 2])
    with left:
        st.image(img.oriented, caption=f"{source_name} ({img.width}x{img.height}, {img.format})", width="stretch")
        q = res.quality
        if q.ok:
            st.caption("Photo check: no problems found.")
        else:
            st.warning("**Photo check:** " + "; ".join(q.warnings) + ". The scores below may be less reliable.")
        with st.popover("About the photo check"):
            st.caption(
                f"Sharpness {q.blur_score:.0f} (below 40 looks blurry), brightness {q.brightness:.0f} of 255, "
                f"contrast {q.contrast:.0f}, {q.clipped_fraction:.0%} pure black or white. These are general "
                "photography rules of thumb, not tuned on the project's data. They never change a score."
            )
        if sample:
            st.button("Clear sample", on_click=clear_sample)

    with right:
        st.subheader("Four-class screen")
        if not four_model:
            st.error("The four-class model is not available. See Model status in the sidebar.")
        else:
            x4, prev4 = model_input(img, four_model.width, four_model.height, four_model.exif_transpose, four_model.pipeline)
            p4, decision = res.four_probs, res.decision
            dn = four_model.display_names
            sf = res.safety
            closest = dn[decision["label"]]
            if sf is not None and sf["status"] == "unfamiliar":
                st.markdown("### Model estimate: **unfamiliar photo, no estimate**")
                st.warning(
                    "This photo looks unlike the leaf photos the model learned from, so the app is holding back its "
                    f"guess. The closest class would be {closest}, but on photos like this the model is often wrong. "
                    "Try a close-up of a single leaf, in focus, filling most of the frame."
                )
            elif (sf is not None and sf["status"] == "not_sure") or decision["not_sure"]:
                top = sf["shift_top"] if sf is not None else decision["top_score"]
                limit = sf["not_sure_threshold_shift"] if sf is not None else decision["threshold"]
                st.markdown("### Model estimate: **not sure**")
                st.info(f"No class scored at least {limit:.2f}. The closest match is {closest} ({top:.3f}). "
                        "Try a closer, sharper photo of one leaf.")
            else:
                st.markdown(f"### Model estimate: **{closest}**")
            if sf is not None:
                show_scores(score_table(four_model.class_names, dn, sf["shift_probs"]))
                st.caption(
                    f"Cautious scores: temperature {sf['T_shift']:.2f}, fitted on photos from datasets the model never saw, "
                    "so a wrong answer on an unfamiliar photo shows a lower score. The class order is the model's own; "
                    f"nothing is retrained. Unknown-photo score {sf['ood_score']:.3f} (flagged above {sf['ood_threshold']:.3f}, "
                    "a limit set so about 1 in 20 familiar validation photos is flagged)."
                )
                with st.expander("Scores calibrated on familiar photos only (the earlier display)"):
                    show_scores(score_table(four_model.class_names, dn, p4))
            else:
                show_scores(score_table(four_model.class_names, dn, p4))
            st.caption(
                "Held-out tests from its four training datasets reached accuracy 0.95 to 0.99; a dataset left out of "
                "training entirely scored 0.50 (Ethiopia) and 0.76 (John Innes Centre), and 35 web photos 0.49. "
                "Treat the estimate as a hint, not a result."
            )

    if decision is not None:
        if show_cam:
            st.markdown("#### Where the four-class model looked")
            show_heatmap(four_model, x4, prev4, decision["label"], key=f"cam4_{img_key}",
                         default_overlay=res.four_overlay)
        else:
            with st.expander(f"What the four-class model sees ({four_model.width}x{four_model.height}, letterboxed)"):
                st.image(prev4)

    res.scan = None
    if leaf_scan and decision is not None:
        st.divider()
        st.subheader("Whole-photo leaf scan")
        sk = ("scan", img_key, adj)
        if st.session_state.get("_scan_key") != sk:
            with st.spinner("Scanning pieces of the photo..."):
                st.session_state["_scan"] = leafscan.scan(img.oriented, four_model, decision["label"])
                st.session_state["_scan_key"] = sk
        sr = st.session_state["_scan"]
        res.scan = sr
        dn = four_model.display_names
        verdict = dn[sr.label]
        if sr.changed:
            st.markdown(f"### Scan estimate: **{verdict}** (changed from {dn[decision['label']]})")
        else:
            st.markdown(f"### Scan estimate: **{verdict}** (same as above)")
        st.caption(sr.reason + f" {sr.n_pieces} pieces scored. Pieces whose top class was: "
                   + ", ".join(f"{dn[k]} {v}" for k, v in sr.piece_counts.items()) + ".")
        sc1, sc2 = st.columns([2, 1])
        sc1.image(leafscan.draw_pieces(sr, four_model.class_names),
                  caption="Outlined: pieces scoring yellow rust (amber) or Septoria (red) at 0.70 or more.",
                  width="stretch")
        sc2.caption(
            "How it works: the photo is cut into overlapping squares (half and three-quarters of the short side), "
            "each square is scored by the same four-class model, and a disease is reported when at least two squares "
            "score it at 0.70 or more. On 35 web photos this changed one answer (a field photo of yellow rust, now "
            "correct): accuracy 0.49 to 0.51. Most web misses are close-ups the scan cannot fix."
        )

    if run_yr19:
        st.divider()
        st.subheader("YellowRust19 host-response category (optional, separate model)")
        if not yr_model:
            st.error("The YellowRust19 model is not available. See Model status in the sidebar.")
        else:
            x6, prev6 = model_input(img, yr_model.width, yr_model.height, yr_model.exif_transpose)
            p6 = res.yr_probs
            top = yr_model.class_names.index(res.yr_top)
            st.markdown(f"Highest-scoring category: **{yr_model.display_names[yr_model.class_names[top]]}**")
            show_scale_guide(yr_model.class_names[top], dict(zip(yr_model.class_names, p6)))
            if decision is not None and (decision["label"] != "yellow_rust" or decision["not_sure"]):
                st.warning(
                    "The four-class screen did not report yellow rust for this image. The two models were never "
                    "validated as a pair, and this category estimate is only meaningful for yellow rust leaves."
                )
            show_scores(score_table(yr_model.class_names, yr_model.display_names, p6))
            st.caption(
                "These six categories are the YellowRust19 dataset's labels (Immune, R, MR, MR-MS, MS, S), "
                "recorded at one field site near Ankara, Türkiye. They are not a percentage of leaf area diseased "
                "and the scores are not the chance of each grade. On the locked YellowRust19 test (817 images) this "
                "model reached accuracy 0.747 and macro-F1 0.688. Without retraining it transferred poorly to an "
                "Ethiopian dataset (specificity 0.195), so do not rely on it outside its source."
            )
            if show_cam:
                st.markdown("#### Where the YellowRust19 model looked")
                show_heatmap(yr_model, x6, prev6, yr_model.class_names[top], key=f"cam6_{img_key}",
                             default_overlay=res.yr_overlay)
            else:
                with st.expander("What the YellowRust19 model sees (896x128, letterboxed, no EXIF rotation)"):
                    st.image(prev6)

    # ---- PDF result card ----
    if decision is not None:
        st.divider()
        note = "The photo was cropped or rotated in the app before scoring." if adjusted else ""
        pdf = result_card(res, img.oriented, four_model, yr_model, note=note)
        stem = (upload.name.rsplit(".", 1)[0] if upload is not None else sample["file"].rsplit(".", 1)[0])[:60]
        st.download_button(
            "Download PDF result card", data=pdf, file_name=f"wheat_result_{stem}.pdf", mime="application/pdf",
            help="One page: photo, heatmap, scores, photo check, limits and the model checkpoint ids.",
        )

    # ---- chat about this result (optional, needs a Groq key) ----
    if decision is not None:
        st.divider()
        st.subheader("Ask about this result")
        api_key = chat.get_api_key()
        if not api_key:
            st.info(
                "The chat is switched off because no Groq API key is set. Add the line `GROQ_API_KEY=your_key` to "
                "a file named `.env` in the app folder (see `.env.example`) and restart the app."
            )
        else:
            st.caption(
                f"Answers come from a language model hosted by Groq ({chat.model_name()}). Only a text summary of "
                "this result and your questions are sent to Groq, never the photo. Answers can be wrong; this is "
                "not agronomic advice."
            )
            context = chat.result_context(res, four_model, yr_model)
            hkey = ("chat", img_key, adj, leaf_scan, bool(yr_model))
            if st.session_state.get("_chat_key") != hkey:
                st.session_state["_chat_key"] = hkey
                st.session_state["_chat"] = []
            history = st.session_state["_chat"]
            with st.expander("What is sent to Groq"):
                st.code(context, language=None)
            for m in history:
                with st.chat_message(m["role"]):
                    st.markdown(m["content"])
            question = st.chat_input("e.g. How sure is this? What does Septoria look like? What should I check next?",
                                     key=f"chat_in_{img_key}")
            if question:
                history.append({"role": "user", "content": question[:2000]})
                with st.chat_message("user"):
                    st.markdown(question)
                with st.chat_message("assistant"):
                    try:
                        answer = st.write_stream(chat.stream_reply(context, history, api_key))
                    except chat.ChatUnavailable as exc:
                        answer = None
                        st.error(str(exc))
                if answer:
                    history.append({"role": "assistant", "content": answer if isinstance(answer, str) else str(answer)})
                else:
                    history.pop()

# ---------------- about ----------------
with st.expander("About the models and data"):
    st.markdown(
        f"""
**Four-class screen (v2)**: ConvNeXt-Tiny (`{FOUR['run_id']}`), classes healthy, yellow rust, Septoria, other wheat
condition. Trained in Notebook 07 on four public sources: Kaggle `kushagra3204/wheat-plant-diseases`, YellowRust19
(Immune leaves counted as healthy), an Ethiopian wheat disease set and the John Innes Centre set on Zenodo (CC BY 4.0),
with balanced sampling across sources. Input: EXIF rotation, resize so the long side is 320 px, letterbox to 320x320,
ImageNet normalisation. Scores use temperature scaling (T = {FOUR['softmax_temperature']:.3f}) fitted on validation
data; below {FOUR['low_confidence_threshold']:.2f} the app says "not sure".

Locked test accuracy, v2 (v1 on the same images): Kaggle 0.979 (0.982), YellowRust19 0.956 (0.010),
Ethiopia 0.988 (0.000), John Innes 0.973 (0.730), 35 web photos 0.486 (0.371). With a source left out of training,
accuracy on that source was 0.50 (Ethiopia) and 0.76 (John Innes). On web photos it found 4 of 9 yellow rust and 1 of 9
Septoria leaves, and its scores were overconfident.

**YellowRust19 category model**: ConvNeXt-Tiny (`{YR['run_id']}`), six host-response categories from the Kaggle
`tolgahayit/yellowrust19-yellow-rust-disease-in-wheat` raw images (Haymana/Ankara, Türkiye). Input: aspect-preserving
896x128 letterbox, ImageNet normalisation. Checkpoint SHA-256 `{YR['checkpoint_sha256']}` (the locked-test checkpoint).

**Heatmaps**: Grad-CAM on the last ConvNeXt stage, computed from the saved weights when you view a result. A visual
aid only; it does not change any score.

**Sample gallery**: 16 held-out test images from the Kaggle and YellowRust19 test splits.

**Not claimed**: early or presymptomatic detection, field-ready diagnosis, performance in other regions, calibrated
probabilities. The two models answer different questions; their metrics are not combined.

Dataset licences are set by their authors; check them before redistributing images or weights.
"""
    )
