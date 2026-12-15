# Wheat leaf disease screening: research prototype app

A web app that scores wheat leaf photos with the project's saved ConvNeXt-Tiny checkpoints.
The screens are React; a small FastAPI backend (`api/main.py`) runs the models. **It does not train
anything.** It is a university research prototype, not a diagnostic tool.

- **Four-class screen, model v2 (always on):** healthy / yellow (stripe) rust / Septoria / other
  wheat condition. Trained in Notebook 07 on four public datasets. Scores are temperature-scaled
  on validation data, and the app says "not sure" when no class reaches 0.30.
- **YellowRust19 category (optional):** the six YellowRust19 host-response categories
  (Immune, R, MR, MR-MS, MS, S). This is not a disease percentage.
- **English, Hindi and Punjabi**, "What to do" advice for Indian growers, an optional AI second
  opinion on the photo and an optional chat about the result.

Exact model details (class order, preprocessing, calibration and their sources) are in
`wheat_app/inference_spec.json`.

## 1. Install (once)

Python 3.10 or newer. CPU is fine. **No Node.js is needed to run the app**: the built screens are
in `web_dist/`.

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
./run_web.sh          # Windows: .venv\Scripts\uvicorn api.main:app --port 8000
```

Open http://localhost:8000. The first load takes a few seconds while the hashes are checked and the
models are loaded; after that they stay in memory. The YellowRust19 model loads the first time it is used.

**On a phone** on the same Wi-Fi: `.venv/bin/uvicorn api.main:app --host 0.0.0.0 --port 8000` and open
`http://<computer-ip>:8000` on the phone. Only do this on a network you trust: there is no login.

## Screens

- **Check a leaf** (start screen, made for farmers): pick a language (English, हिन्दी, ਪੰਜਾਬੀ), take or
  choose a photo (or try a sample leaf), and get one big result with how sure the model is, **What to do**
  with a Kisan Call Centre button, a PDF card, an optional **second opinion** and an optional chat.
  Everything technical is under **Advanced details**: options (heatmaps, whole-photo leaf scan,
  YellowRust19), crop and rotate, all scores, cautious scores, Grad-CAM for any class, leaf-scan
  pieces, the YellowRust19 scale, photo-check numbers and model ids.
- **Many photos**: up to 100 photos with a progress bar, summary counts, filter and search, and
  downloads: a **CSV** (same `prob_*` columns as `predict_cli.py`, plus photo-check columns and each
  file's SHA-1) or a **ZIP** with the CSV, a README, one PDF card per photo and, if on, heatmaps.
  Unreadable files get an error row instead of stopping the batch.
- **Results dashboard**: the reported test results (numbers in `wheat_app/results.py`, copied from
  `reports/v2/RESULTS_v2_from_colab.md`; `tests/test_home.py` checks them against that report).
- **About the model**: model status, method, limits, dataset credits and privacy.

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
3. **YellowRust19 category (if on)**: convert to RGB with **no** EXIF rotation (as in Notebooks
   02 to 04), shrink to fit 896x128, same padding and normalisation, softmax, highest score.
   Rotate photos so the leaf runs left to right ("Make the leaf horizontal" helps).
4. **Heatmaps (Grad-CAM):** which parts of the image most raised the score of the reported class
   (or any class you pick). Uses the last ConvNeXt stage (a 10x10 grid for the four-class model,
   28x4 for YellowRust19). It changes no score and is a visual aid, not a lesion map.
5. **Photo-quality check:** warns about blur, very dark or bright photos, low contrast, large pure
   black or white areas, and very small images (`wheat_app/quality.py`, general rules of thumb, not
   tuned on any test set). It never blocks scoring or changes a score.
6. **Crop or rotate:** with no adjustment the original file is scored unchanged, so scores still
   match the notebooks. With an adjustment, both models score the image as shown, and the PDF card
   says it was adjusted.
7. **PDF result card:** one A4 page with the photo, heatmap, scores, photo check, the limits and the
   checkpoint hashes (`wheat_app/report.py`).
8. **Sample leaves:** 16 held-out test images from the Kaggle and YellowRust19 test splits
   (`sample_images/`, listed in `manifest.json`).

### Unknown-photo check and cautious scores (Notebook 08, optional file)

If `checkpoints/four_class_v2/ood_calibration_v1.npz` from Notebook 08 is present, the four-class screen:

- **flags unfamiliar photos**: the photo's 768-number feature vector (just before the classifier) is far from the
  training photos, so the app shows "unfamiliar photo, no estimate" instead of a guess. The limit flags about 1 in 20
  familiar validation photos;
- shows **cautious scores**: softmax(logits / T_shift), with T_shift fitted on photos from datasets the model never
  saw (the two leave-one-source-out models from Notebook 07), plus a "not sure" limit for those scores. The predicted
  class never changes; only how sure the app claims to be.

Nothing is retrained and no test split or web photo was used to choose these values. The file is NumPy data loaded
without pickle and is refused if it was made for a different checkpoint. Without it the app works as before
(`/api/status` shows `"ood": {"on": false}`). Evaluate once on the web photos with
`python scripts/ood_web_eval.py --web ../web_test` (writes `docs/OOD_WEB_EVAL.md`).

### Whole-photo leaf scan

Turn on **Scan the whole photo for leaves** (Advanced details, or on the Many photos screen) for whole-plant or
field photos. The photo is cut into overlapping squares (1/2 and 3/4 of the short side, 50% overlap, at most 40),
each square goes through the same v2 preprocessing and calibrated four-class model, and yellow rust or Septoria is
reported when at least 2 squares score it at 0.70 or more. Otherwise the normal estimate stands.
Code: `wheat_app/leafscan.py`, tests: `tests/test_leafscan.py`. On the 35 web photos it changed one answer
(yr_08, a field photo, now correct): accuracy 0.486 to 0.514. About 1.5 s extra per photo on a fast CPU.

### Languages and "What to do" advice

Menus, results and advice are in English, Hindi and Punjabi (`frontend/src/lib/ui-strings.ts`,
`wheat_app/i18n.py`). The advice for each result (`wheat_app/advice.py`) cites Indian public sources
(ICAR-IIWBR Karnal, the Directorate of Plant Protection, the Kisan Call Centre 1800-180-1551 and the KVK
portal); doses are only given where such a source states them, otherwise it says to ask the local KVK.
The Hindi and Punjabi text was written for this prototype and should be checked by a native speaker and an
agronomist before real use.

### Ask about this result (chat) and second opinion (both optional)

Both use Groq and the same key. Get a key at console.groq.com, copy `.env.example` to `.env` in the app
folder, put the key after `GROQ_API_KEY=` and restart. The `GROQ_API_KEY` environment variable also works.
Without a key both are switched off. `.env` is in `.gitignore`; never share it.

- **Chat** (`wheat_app/chat.py`, default model `openai/gpt-oss-120b`, change with `WHEAT_CHAT_MODEL`): explains
  the result, the diseases and the model's limits, in the selected language. Only text is sent.
- **Second opinion** (`wheat_app/vision.py`, default `qwen/qwen3.8-27b`, change with `WHEAT_VISION_MODEL`):
  a general vision model looks at the photo and the app says whether it agrees. It never changes the
  app's scores.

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

Photos are processed in memory by the computer running the app. The API keeps only the last few
results in memory (for the heatmap, PDF, chat and second-opinion buttons); nothing is written to disk.
Two exceptions, both only when you press them: **Ask about this result** sends your questions and a text
summary of the result (never the photo) to Groq, and **Get a second opinion** sends a smaller copy of the
photo (up to 1024 px) to Groq's vision model. If you host the app on a server, photos are sent to that server.

## Checks

```bash
.venv/bin/python -m pytest -q tests          # no real checkpoints needed (stand-in weights)
.venv/bin/python scripts/api_check.py        # real weights: API scores == direct Python code path
```

The tests confirm the preprocessing tensors are identical to the Notebook 07 and Notebook 04 code
(copied verbatim into the tests), the temperature and "not sure" rule, upload rejections, that a
checkpoint with a wrong hash, the wrong class order, the wrong temperature or the v1 run id is refused,
and that every API endpoint the screens use works (`tests/test_api.py`).

### Parity check with the real checkpoint

Done 6 Dec 2026 with the real `model_v2.pt`: on 50 images the notebook scored (35 web photos and 15
gallery samples), the predicted class matched 50/50, median score difference 0.00001, largest 0.025.
See `docs/PARITY_CHECK.md`.

```bash
python scripts/parity_check.py --images path/to/web_test/images \
    --csv predictions_v2_external_web_photos_v1.csv --out docs/parity_results_v2.csv
python scripts/predict_cli.py path/to/img1.jpg --yr19 --csv scores.csv
```

## Change the screens

Needs Node 20+: `cd frontend && npm install && npm run dev` (opens on :5173 and talks to the API
on :8000). `npm run build` rebuilds `web_dist/`, which is what `run_web.sh` serves.

- `src/pages/` one file per screen; `src/components/` the cards (result, advice, chat, ...)
- `src/components/ui/` buttons, cards, switches: change the look here
- `src/index.css` colours and fonts; `src/lib/classes.ts` the colour per disease
- `src/lib/ui-strings.ts` menu and button words in each language; advice, second opinion and chat
  words are in `wheat_app/i18n.py` and `wheat_app/advice.py`
- `src/lib/api.ts` + `src/lib/types.ts` must match `api/main.py`

## Files

```
run_web.sh                    starts the app on http://localhost:8000
api/main.py                   FastAPI backend: wraps wheat_app/ and serves web_dist/
web_dist/                     the built React screens (no Node needed to run)
frontend/                     React + TypeScript source (Vite, Tailwind); only to change the screens
wheat_app/scoring.py          scores one or many images; CSV and ZIP export
wheat_app/models.py           hash check, checkpoint checks, calibrated inference, "not sure" rule
wheat_app/preprocessing.py    upload checks and notebook-exact preprocessing (v2 and YellowRust19)
wheat_app/gradcam.py          Grad-CAM heatmaps
wheat_app/leafscan.py         whole-photo leaf scan
wheat_app/ood.py              unknown-photo check and cautious scores (Notebook 08 file)
wheat_app/quality.py          photo-quality warnings
wheat_app/adjust.py           crop and rotate helper
wheat_app/report.py           PDF result card
wheat_app/advice.py           "What to do" advice with sources (English, Hindi, Punjabi)
wheat_app/i18n.py             translated result, advice and chat words
wheat_app/chat.py             optional chat (Groq)
wheat_app/vision.py           optional second opinion (Groq vision model)
wheat_app/results.py          reported results shown on the dashboard
wheat_app/config.py           where paths come from (config file / env vars / defaults)
wheat_app/inference_spec.json verified model spec, version 2.0
scripts/verify_checkpoints.py hash and metadata check
scripts/predict_cli.py        score files from the command line
scripts/parity_check.py       compare app scores with the notebook's prediction CSV
scripts/api_check.py          compare API scores with the direct code path (real weights)
scripts/ood_web_eval.py       one-off evaluation of the unknown-photo check on the web photos
tests/                        checkpoint-free tests
checkpoints/                  put the downloaded .pt files here (not included)
```

The earlier Streamlit version of this app is in the git history (commit `fcc552f`, files
`app/streamlit_app.py`, `app/app_pages/`, `app/wheat_app/ui.py`).
