"""Score many photos at once, then download a CSV or a ZIP of heatmaps and PDF result cards.

Photos are processed in memory on the machine running this app and are not saved.
"""
from __future__ import annotations

import hashlib
from datetime import datetime

import pandas as pd
import streamlit as st

from wheat_app.report import LIMITS_TEXT
from wheat_app.scoring import build_zip, result_row, rows_to_csv, score_files, status_label
from wheat_app.ui import CFG, PROTOTYPE_WARNING, load_models, ood_or_none, sidebar_status

MAX_FILES = 100

st.title("Score many photos")
st.warning(PROTOTYPE_WARNING)

with st.sidebar:
    st.header("Batch options")
    run_yr19 = st.checkbox("Also estimate the YellowRust19 category", key="batch_yr19",
                           help="Slower. Photos are not rotated for this model, so the leaf should already run left to right.")
    heatmaps = st.checkbox("Make heatmaps (slower)", value=False, key="batch_cam",
                           help="Adds a Grad-CAM image per photo to the ZIP and the PDF cards. Roughly doubles the time.")
    leaf_scan = st.checkbox("Scan each whole photo for leaves (slower)", value=False, key="batch_scan",
                            help="For whole-plant or field photos. Adds scan_estimate columns to the table and CSV.")

four, four_err, yr, yr_err = load_models(run_yr19)
ood, ood_err = ood_or_none(four)
sidebar_status(four, four_err, yr, yr_err, run_yr19, ood=ood, ood_err=ood_err,
               privacy_extra=" Batch results stay in this browser session until you close the tab or press Clear.")

files = st.file_uploader(
    f"Upload up to {MAX_FILES} wheat leaf photos (JPEG or PNG, one leaf per photo)",
    type=["jpg", "jpeg", "png"], accept_multiple_files=True,
    key=f"batch_files_{st.session_state.get('batch_uploader_key', 0)}",
)

if not four:
    st.error("The four-class model is not available. See Model status in the sidebar.")
    st.stop()

if files:
    if len(files) > MAX_FILES:
        st.error(f"{len(files)} photos selected. Please score at most {MAX_FILES} at a time.")
        st.stop()
    payload = [(f.name, f.getvalue()) for f in files]
    batch_id = hashlib.sha1(b"".join(hashlib.sha1(d).digest() for _, d in payload)).hexdigest()[:12]
    settings = (batch_id, bool(yr), heatmaps, ood.sha256 if ood else None, leaf_scan)
    done = st.session_state.get("batch_results")
    if done is None or done["settings"] != settings:
        st.button(f"Score {len(payload)} photo{'s' if len(payload) != 1 else ''}", type="primary", key="go",
                  on_click=lambda: st.session_state.update(batch_go=True))
        if st.session_state.pop("batch_go", False):
            bar = st.progress(0.0, text="Starting...")
            started = datetime.now()

            def progress(i, n, name):
                bar.progress(i / n if n else 1.0, text=f"Scoring {i + 1} of {n}: {name}" if i < n else "Done")

            results = score_files(payload, four, yr, CFG.max_upload_mb * 1024 * 1024, heatmaps=heatmaps,
                                  progress=progress, ood=ood, leaf_scan=leaf_scan)
            secs = (datetime.now() - started).total_seconds()
            st.session_state.batch_results = {"settings": settings, "results": results, "seconds": secs,
                                              "when": datetime.now().astimezone()}
            st.rerun()
        st.stop()
else:
    st.session_state.pop("batch_results", None)
    st.info(
        "Pick several photos at once (Cmd-click or Shift-click in the file dialog, or drag a selection here). "
        "Each photo gets a four-class estimate, a photo-quality check and, if ticked, the YellowRust19 category. "
        "You can then download everything as a CSV or a ZIP with a PDF result card per photo."
    )
    st.stop()

# ---------------- results ----------------
done = st.session_state.batch_results
results = done["results"]
rows = [result_row(r, four, yr) for r in results]
ok = [r for r in results if not r.error]
failed = [r for r in results if r.error]
dn = four.display_names

st.success(f"Scored {len(ok)} of {len(results)} photos in {done['seconds']:.0f} s"
           + (f"; {len(failed)} could not be read." if failed else "."))

# summary
counts = {dn[n]: 0 for n in four.class_names}
counts["Not sure"] = 0
if ood is not None:
    counts["Unfamiliar photo"] = 0
for r in ok:
    counts[status_label(r, four)] += 1
m = st.columns(len(counts) + 1)
for col, (k, v) in zip(m, counts.items()):
    col.metric(k, v)
m[-1].metric("Photo warnings", sum(1 for r in ok if not r.quality.ok))
st.caption(
    "Counts are model estimates, not confirmed diagnoses. On photos unlike its training data the model was right "
    "only about half the time, so treat a field summary as a guide to which leaves to check by eye."
    + (" 'Unfamiliar photo' means the photo looked unlike the training photos, so no estimate is given; "
       "scores are cautious scores (see the single-photo page)." if ood is not None else "")
)

# table
table = pd.DataFrame([{
    "Photo": r.thumb,
    "File": r.name,
    "Estimate": status_label(r, four),
    "Score": (r.safety["shift_top"] if r.safety else r.decision["top_score"]) if r.decision else None,
    **({"YellowRust19": yr.display_names[r.yr_top] if r.yr_top else ""} if yr else {}),
    **({"Leaf scan": (dn[r.scan.label] + (" (changed)" if r.scan.changed else "")) if r.scan else ""}
       if done["settings"][-1] else {}),
    "Photo check": r.error or r.quality.summary(),
} for r in results])

f1, f2 = st.columns([2, 1])
pick = f1.multiselect("Show estimates", list(counts) + (["Error"] if failed else []), key="batch_filter",
                      placeholder="All")
only_warn = f2.toggle("Only photos with warnings", key="batch_warn_only")
view = table
if pick:
    view = view[view["Estimate"].isin(pick)]
if only_warn:
    view = view[view["Photo check"] != "OK"]


def _thumb_uri(im):
    import base64
    import io
    if im is None:
        return None
    b = io.BytesIO()
    im.save(b, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


shown = view.assign(Photo=view["Photo"].map(_thumb_uri))
st.dataframe(
    shown, hide_index=True, width="stretch", row_height=64,
    column_config={
        "Photo": st.column_config.ImageColumn("Photo", width="small"),
        "Score": st.column_config.ProgressColumn("Model score", min_value=0.0, max_value=1.0, format="%.3f"),
    },
)

# one photo in detail
with st.expander("Look at one photo in detail"):
    names = [f"{i + 1}. {r.name}" for i, r in enumerate(results)]
    i = names.index(st.selectbox("Photo", names, key="batch_detail"))
    r = results[i]
    if r.error:
        st.error(r.error)
    else:
        c1, c2, c3 = st.columns(3)
        c1.image(r.photo, caption=r.name, width="stretch")
        c2.image(r.four_overlay or r.four_preview, width="stretch",
                 caption="Grad-CAM for the estimate" if r.four_overlay else "What the four-class model sees")
        with c3:
            st.dataframe(pd.DataFrame({"Class": [dn[n] for n in four.class_names],
                                       "Score": r.safety["shift_probs"] if r.safety else r.four_probs})
                         .sort_values("Score", ascending=False), hide_index=True, width="stretch",
                         column_config={"Score": st.column_config.ProgressColumn(
                             "Model score", min_value=0.0, max_value=1.0, format="%.3f")})
            if not r.quality.ok:
                st.warning("; ".join(r.quality.warnings))

# downloads
st.subheader("Download")
stamp = done["when"].strftime("%Y%m%d_%H%M")
readme = (
    "Wheat leaf screening, batch results (research prototype)\n"
    f"Created {done['when'].strftime('%d %b %Y %H:%M %Z')}, {len(results)} photos.\n"
    f"Four-class model {four.run_id}, checkpoint SHA-256 {four.sha256}\n"
    + (f"YellowRust19 model {yr.run_id}, checkpoint SHA-256 {yr.sha256}\n" if yr else "")
    + "\nresults.csv  one row per photo; status is answered / not_sure / unfamiliar; cautious_prob_* are the "
    "shift-aware scores the app shows; prob_* are the scores calibrated on familiar photos, yr19_prob_* the six "
    "YellowRust19 category scores; quality_* are rule-of-thumb photo checks that do not change any score.\n"
    "cards/       one PDF result card per photo.\n"
    + ("heatmaps/    Grad-CAM images (a coarse visual aid, not a lesion map).\n" if heatmaps else "")
    + "\n" + LIMITS_TEXT + "\n"
)
d1, d2, d3 = st.columns(3)
d1.download_button("Download CSV", rows_to_csv(rows), file_name=f"wheat_batch_{stamp}.csv", mime="text/csv",
                   width="stretch")
zip_key = ("zip", done["settings"])
if st.session_state.get("batch_zip", (None,))[0] != zip_key:
    if d2.button("Prepare ZIP with PDF cards" + (" and heatmaps" if heatmaps else ""), width="stretch"):
        with st.spinner(f"Making {len(ok)} PDF cards..."):
            st.session_state.batch_zip = (zip_key, build_zip(results, four, yr, heatmaps=heatmaps, cards=True,
                                                            readme=readme))
        st.rerun()
else:
    d2.download_button("Download ZIP", st.session_state.batch_zip[1], file_name=f"wheat_batch_{stamp}.zip",
                       mime="application/zip", width="stretch", type="primary")


def _clear():
    for k in ("batch_results", "batch_zip"):
        st.session_state.pop(k, None)
    st.session_state.batch_uploader_key = st.session_state.get("batch_uploader_key", 0) + 1


d3.button("Clear and start again", on_click=_clear, width="stretch")
