# Wheat leaf disease screening: research prototype app

A small Streamlit app that scores one uploaded wheat leaf photo with the project's saved
ConvNeXt-Tiny checkpoints. **It does not train anything.** It is a university research
prototype, not a diagnostic tool.

- **Four-class screen, model v2 (always on):** healthy / yellow (stripe) rust / Septoria / other
  wheat condition. Trained in Notebook 07 on four public datasets. Scores are temperature-scaled
  on validation data, and the app says "not sure" when no class reaches 0.30.
- **YellowRust19 category (optional):** the six YellowRust19 host-response categories
  (Immune, R, MR, MR-MS, MS, S). This is not a disease percentage.

Exact model details (class order, preprocessing, calibration and their sources) are in
`wheat_app/inference_spec.json`.

## 1. Install (once)

Python 3.10 or newer. CPU is fine.

```bash
cd app
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Get the checkpoints (once)

The weights are too big to ship with the app. Download these two files from Google Drive,
`My Drive/Wheat_Crop_Analysis/`:

| Drive path | Put it at |
|---|---|
| `models/multisource_four_class/convnext_tiny_multisource_four_class_v2/app_export/model_v2.pt` (111 MB) | `checkpoints/four_class_v2/model_v2.pt` |
| `models/yellowrust19/convnext_tiny_highres_v1/best_macro_f1.pt` (334 MB) | `checkpoints/yellowrust19/best_macro_f1.pt` |

To keep the files somewhere else, copy `app_config.example.json` to `app_config.json` and edit the
paths, or set `WHEAT_FOUR_CLASS_CHECKPOINT` / `WHEAT_YR19_CHECKPOINT`. Relative paths are relative
to this `app` folder.

## 3. Verify the checkpoints (once)

The `.pt` files are saved with pickle, which can run code when loaded, so the app checks each
file's SHA-256 before opening it. Both hashes are pinned in `wheat_app/inference_spec.json`:

- Four-class v2: `fa766701…21b7`, written by Notebook 07's app export (`inference_spec_v2.json`).
- YellowRust19: `06b9a789…68b9`, the checkpoint used in the locked test.

```bash
python scripts/verify_checkpoints.py
```

This also checks the run id, class order, input size, temperature, "not sure" threshold and head
size stored inside each checkpoint. The old v1 four-class file (`best_val_macro_f1.pt`) is refused.

## 4. Run

```bash
streamlit run streamlit_app.py
```

Open the address it prints (usually http://localhost:8501). The first load takes a few seconds
while the hashes are checked and the models are loaded; after that they stay in memory.

## What the app does

1. Checks the upload: JPEG or PNG, at most 20 MB and 50 megapixels, at least 32 px per side,
   not corrupt or truncated.
2. **Four-class screen (v2)**, the same steps as Notebook 07:
   - the notebook's image-cache step, in memory: apply the phone rotation (EXIF) tag, convert to
     RGB, shrink so the long side is at most 1024 px and the short side at most 512 px, JPEG quality 95;
   - resize so the long side is exactly 320 px (enlarging small photos), pad to 320x320 with RGB
     (124,116,104), ImageNet normalisation;
   - scores = softmax(logits / 0.603), the temperature fitted on validation data;
   - result = the highest score, or "not sure" if that score is below 0.30 (chosen on validation;
     it never triggered there, so it rarely fires).
   The v1 0.88 yellow rust rule is gone; it only applied to the v1 model.
3. **YellowRust19 category (if ticked)**: convert to RGB with **no** EXIF rotation (as in Notebooks
   02 to 04), shrink to fit 896x128, same padding and normalisation, softmax, highest score.
   Rotate photos before uploading so the leaf runs left to right.
4. **Heatmaps (Grad-CAM, on by default, sidebar toggle):** which parts of the image most raised
   the score of the reported class (or any class picked from a menu). Uses the last ConvNeXt stage
   (a 10x10 grid for the four-class model, 28x4 for YellowRust19). It changes no score and is a
   visual aid, not a lesion map.
5. **Sample gallery:** 16 held-out test images from the Kaggle and YellowRust19 test splits
   (`sample_images/`, listed in `manifest.json`).
6. **Scale guide (YellowRust19):** a six-step Immune → S strip with the top category highlighted.
7. Shows the scores for every class, the limits of each model, and the padded image each model sees.

### Unknown-photo check and cautious scores (Notebook 08, optional file)

If `checkpoints/four_class_v2/ood_calibration_v1.npz` from Notebook 08 is present, the four-class screen:

- **flags unfamiliar photos**: the photo's 768-number feature vector (just before the classifier) is far from the
  training photos, so the app shows "unfamiliar photo, no estimate" instead of a guess. The limit flags about 1 in 20
  familiar validation photos;
- shows **cautious scores**: softmax(logits / T_shift), with T_shift fitted on photos from datasets the model never
  saw (the two leave-one-source-out models from Notebook 07), plus a "not sure" limit for those scores. The predicted
  class never changes; only how sure the app claims to be.

Nothing is retrained and no test split or web photo was used to choose these values. The file is NumPy data loaded
without pickle and is refused if it was made for a different checkpoint. Without it the app works as before.
Evaluate once on the web photos with `python scripts/ood_web_eval.py --web ../web_test` (writes
`docs/OOD_WEB_EVAL.md`). CSV exports gain `status`, `unfamiliar_photo`, `unknown_photo_score` and `cautious_prob_*`.

### Phase 1 additions (6 Dec 2026)

The app has three pages (left sidebar): **Home**, **Score one photo** and **Score many photos**.

- **Home (landing page and dashboard):** introduction, quick start buttons, headline numbers, a results dashboard (v1 vs v2 by test set, unseen datasets, web photos by class, training data), how it works, sample leaves to try, limits and dataset credits. Numbers live in `wheat_app/results.py`, copied from `reports/v2/RESULTS_v2_from_colab.md`; `tests/test_home.py` checks them against that report.

- **Photo-quality check:** warns about blur, very dark or bright photos, low contrast, large
  pure black or white areas, and very small images. These are general photography rules of thumb
  (`wheat_app/quality.py`), not tuned on any project test set. They never block scoring or change a score.
- **Crop or rotate the photo** (single-photo page): rotate in 90 degree steps, trim each edge, or
  "Make the leaf horizontal" for the YellowRust19 strip. With no adjustment the original file is
  scored unchanged, so scores still match the notebooks. With an adjustment, both models score the
  image as shown, and the PDF card says it was adjusted.
- **PDF result card:** one A4 page with the photo, heatmap, scores, photo check, the limits and the
  checkpoint hashes (`wheat_app/report.py`, needs `fpdf2`).
- **Batch scoring:** up to 100 photos at once with a progress bar, summary counts, a filterable
  table with thumbnails and a detail view. Download a **CSV** (same `prob_*` columns as
  `predict_cli.py`, plus photo-check columns and each file's SHA-1) or a **ZIP** with the CSV,
  a README, one PDF card per photo and, if ticked, Grad-CAM images. Unreadable files get an error
  row instead of stopping the batch. Results stay in the browser session only.

## How good is it?

Locked test accuracy of the four-class model (v1 on the same images in brackets):

| Test set | v2 | v1 |
|---|---|---|
| Kaggle (2,387) | 0.979 | 0.982 |
| YellowRust19 (817) | 0.956 | 0.010 |
| Ethiopia (82) | 0.988 | 0.000 |
| John Innes Centre, Zenodo (74) | 0.973 | 0.730 |
| Web photos (35) | 0.486 | 0.371 |

The four source test sets come from the same datasets used for training. Two better guides to a
new farm: with a dataset left out of training, accuracy on it was 0.50 (Ethiopia) and 0.76 (John
Innes); and on 35 web photos it was 0.49, finding 4 of 9 yellow rust and 1 of 9 Septoria leaves.
Scores are well calibrated on the source tests (ECE 0.01 to 0.02) but overconfident on web photos
(ECE 0.48).

## Privacy and retention

Uploaded images are processed in memory by the computer running the app. They are not written
to disk, logged or sent elsewhere, and Streamlit usage statistics are switched off
(`.streamlit/config.toml`). If you host the app on a server, images are sent to that server.

## Checks

```bash
python -m pytest -q tests      # 42 checks, no real checkpoints needed
```

They confirm the preprocessing tensors are identical to the Notebook 07 and Notebook 04 code
(copied verbatim into the tests), the temperature and "not sure" rule, upload rejections, and that
a checkpoint with a wrong hash, the wrong class order, the wrong temperature, or the v1 run id is refused.

### Parity check with the real checkpoint

Done 6 Dec 2026 with the real `model_v2.pt`: on 50 images the notebook scored (35 web photos and 15
gallery samples), the predicted class matched 50/50, median score difference 0.00001, largest 0.025.
See `docs/PARITY_CHECK.md`.

```bash
python scripts/parity_check.py --images path/to/web_test/images \
    --csv predictions_v2_external_web_photos_v1.csv --out docs/parity_results_v2.csv
python scripts/predict_cli.py path/to/img1.jpg --yr19 --csv scores.csv
```

Scores should agree to about the third decimal place (the notebook used fp16 on a GPU). This only
reproduces numbers already reported; do not use it to change thresholds or models.

## Files

```
streamlit_app.py              page navigation
app_pages/home.py             landing page and results dashboard
wheat_app/results.py          reported results shown on Home
app_pages/single_photo.py     score one photo (crop/rotate, photo check, heatmaps, PDF card)
app_pages/batch.py            score many photos (CSV and ZIP export)
wheat_app/ui.py               shared model loading and sidebar
wheat_app/scoring.py          scores one or many images; CSV and ZIP export
wheat_app/quality.py          photo-quality warnings
wheat_app/adjust.py           crop and rotate helper
wheat_app/report.py           PDF result card
wheat_app/ood.py              unknown-photo check and cautious scores (Notebook 08 file)
scripts/ood_web_eval.py       one-off evaluation of that check on the web photos
wheat_app/config.py           where paths come from (config file / env vars / defaults)
wheat_app/preprocessing.py    upload checks and notebook-exact preprocessing (v2 and YellowRust19)
wheat_app/models.py           hash check, checkpoint checks, calibrated inference, "not sure" rule
wheat_app/gradcam.py          Grad-CAM heatmaps
wheat_app/inference_spec.json verified model spec, version 2.0
scripts/verify_checkpoints.py hash and metadata check
scripts/predict_cli.py        score files from the command line
scripts/parity_check.py       compare app scores with the notebook's prediction CSV
tests/                        checkpoint-free tests
checkpoints/                  put the downloaded .pt files here (not included)
```

## Whole-photo leaf scan (added 6 Dec 2026)

Tick **Scan the whole photo for leaves** (single photo) or **Scan each whole photo for leaves** (batch) for
whole-plant or field photos. The photo is cut into overlapping squares (1/2 and 3/4 of the short side, 50% overlap,
at most 40), each square goes through the same v2 preprocessing and calibrated four-class model, and yellow rust or
Septoria is reported when at least 2 squares score it at 0.70 or more. Otherwise the normal estimate stands.
Code: `wheat_app/leafscan.py`, tests: `tests/test_leafscan.py`. No retraining, no new model download.
On the 35 web photos it changed one answer (yr_08, a field photo, now correct): accuracy 0.486 to 0.514
(39 photos: 0.538 to 0.564). About 1.5 s extra per photo on a fast CPU, more on a 2-core laptop.
Most remaining web misses are single-leaf close-ups, which a leaf finder cannot fix.

## Ask about this result (chat, added 6 Dec 2026)

Under each single-photo result there is an optional chat that explains the result, the diseases and the model's
limits. It uses a language model hosted by Groq (default `openai/gpt-oss-120b`; change with the
`WHEAT_CHAT_MODEL` environment variable). Code: `wheat_app/chat.py`, tests: `tests/test_chat.py`.

Setup: get a key at console.groq.com, then copy `.env.example` to `.env` in the app folder and put the key
after `GROQ_API_KEY=`, and restart the app. The `GROQ_API_KEY` environment variable or `.streamlit/secrets.toml`
also work. Without a key the chat is switched off. `.env` and `secrets.toml` are in `.gitignore`; never share them.

Privacy: only a text summary of the result (estimate, scores, scan and photo-check notes) and your questions are
sent to Groq. The photo is never sent. The sidebar privacy note says this.
