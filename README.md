# Wheat Crop Analysis

**A wheat leaf disease screening tool that is honest about when it might be wrong.**

A university research project. ConvNeXt-Tiny models classify wheat leaf photos as healthy, yellow (stripe) rust,
Septoria or another wheat condition. A web app (React screens, FastAPI backend) scores new photos with the saved
checkpoints, explains each answer in English, Hindi or Punjabi, says what to do next, and warns when the answer should
not be trusted.

> **Research prototype, not a diagnostic tool.** App outputs are model estimates. Confirm any disease with a local
> agriculture expert before acting on it. See [Limitations and responsible use](#limitations-and-responsible-use).

| Start screen | Result and what to do | On a phone, in Hindi |
|---|---|---|
| ![Start screen](docs/screenshots/react/01_start.jpg) | ![Result for a yellow rust sample](docs/screenshots/react/02_result.jpg) | ![Phone result in Hindi](docs/screenshots/react/04_phone_hindi.jpg) |

| Advanced details: scores and Grad-CAM | Score many photos (with leaf scan) | Results dashboard |
|---|---|---|
| ![Advanced details with heatmap](docs/screenshots/react/03_advanced_heatmap.jpg) | ![Batch scoring](docs/screenshots/react/05_batch.jpg) | ![Results dashboard](docs/screenshots/react/06_results_dashboard.jpg) |

All screenshots are from the app running the real v2 model on the held-out sample images in `app/sample_images/`.

## Key results

Four-class model **v2** (trained in [Notebook 07](notebooks/07_Final_Multisource_Four_Class_Training.ipynb) on four
public datasets). Accuracy, each test set scored once:

| What is tested | Photos | v2 | v1 (Kaggle only) |
|---|---|---|---|
| **Same sources as training** (locked test splits) | | | |
| Kaggle wheat plant diseases | 2,387 | 0.979 | 0.982 |
| YellowRust19 | 817 | 0.956 | 0.010 |
| Ethiopia wheat leaf | 82 | 0.988 | 0.000 |
| John Innes Centre (Zenodo) | 74 | 0.973 | 0.730 |
| **A source left out of training** | | | |
| Ethiopia, model trained without it | 82 | 0.500 | n/a |
| John Innes, model trained without it | 74 | 0.757 | n/a |
| **Public web photos** (never used for training or tuning) | 35 | 0.486 | 0.371 |

YellowRust19 six-category model, locked test (817 images): accuracy 0.747, macro-F1 0.688.

**What these numbers mean.** On photos like its training data, the model is very accurate and well calibrated (ECE
0.01 to 0.02). On photos from a new source it is much weaker and overconfident (ECE 0.48 on web photos). It mostly
falls back to "other wheat condition". This gap (**domain shift**) is the project's main finding. It is why the app
is built around safeguards rather than a single confident answer.

Full breakdown, confusion matrices and a failure gallery: **[docs/ERROR_ANALYSIS.md](docs/ERROR_ANALYSIS.md)**.

## Safeguards

| Safeguard | What it does | Measured effect |
|---|---|---|
| Calibrated scores + "not sure" | Temperature scaling (T = 0.603); no answer when the top score is below 0.30 | ECE 0.01 to 0.02 on source tests. Never triggered on web photos, where wrong answers were confident |
| Photo-quality check | Warns about blur, darkness, glare, low contrast and tiny images; never changes a score | Rules of thumb, not tuned on test data |
| Whole-photo leaf scan | Scores overlapping squares of field photos and reports a disease found in at least 2 squares | Web photos 0.486 → 0.514 (one field photo fixed) |
| Unknown-photo check (optional, Notebook 08) | Flags photos far from the training photos in feature space; cautious scores | Flags about 1 in 20 familiar validation photos |
| **Vision second opinion** (optional) | A general vision model looks at the same photo on request; the app shows green if it agrees, amber if not | Flagged **14 of 18** v2 mistakes on 35 web photos, with **0 false warnings in 17** correct answers (1 in 21 on all 39) |

When v2 and the second opinion agree, the shared answer was right in 17 of 21 cases (81%) on the 35 web photos.
These are public photos the vision model may have seen during its own training, so treat its numbers as optimistic.

## Features

The app in `app/` (React screens served by a FastAPI backend):
- **Check a leaf (made for farmers):** pick a language, take or choose a photo, and get one big result with how sure
  the model is, then **What to do**: advice for each class, every tip cited to an Indian public source (ICAR-IIWBR
  and others), with a Kisan Call Centre (1800-180-1551) button and a one-page **PDF result card**.
- **English, Hindi and Punjabi** for menus, results, advice and chat answers.
- **Advanced details:** calibrated scores for all four classes, Grad-CAM heatmap for any class, crop and rotate,
  photo-quality check, whole-photo leaf scan, optional YellowRust19 host-response category, model ids.
- **Second opinion and chat (optional, Groq):** the vision second opinion above, and a chat that sees only a text
  summary of the result, never the photo.
- **Many photos:** up to 100 at once, filterable table, **CSV** or **ZIP** export (CSV, README, PDF cards, heatmaps).
- **Results dashboard:** the results above as charts.
- **Checks:** SHA-256 and metadata check of every checkpoint before loading; 66 checkpoint-free tests (including
  every API endpoint); parity check against the notebook's own predictions (50/50 classes matched); `api_check.py`
  confirms the web app gives exactly the same scores as the direct Python code.

## How it works

![Architecture](docs/figures/architecture.png)

```mermaid
flowchart LR
    A[Photo] --> B[Photo check<br/>EXIF rotate, crop,<br/>quality warnings]
    B --> C[Preprocess<br/>letterbox 320×320]
    C --> D[ConvNeXt-Tiny v2<br/>4 classes]
    D --> E[Calibration<br/>T = 0.60, not sure below 0.30]
    E --> F[Result<br/>scores, Grad-CAM,<br/>PDF card, CSV]
    D -.-> G[Optional extras<br/>leaf scan, unknown-photo check,<br/>YellowRust19 category]
    G -.-> F
    B -.-> H[Vision second opinion<br/>photo sent only on button press]
    H -.->|agree / disagree flag| F
    F -.-> I[Chat<br/>text summary only]
```

Exact model details (class order, preprocessing, calibration and where each value comes from) are in
[`app/wheat_app/inference_spec.json`](app/wheat_app/inference_spec.json) and
[`inference_spec_v2.json`](inference_spec_v2.json).

## Repository layout

| Path | What it is |
|---|---|
| [`app/`](app/) | Web app: `api/` (FastAPI), `web_dist/` (built React screens), `frontend/` (React source), `wheat_app/` (model code), tests and scripts. Full guide: [`app/README.md`](app/README.md) |
| [`notebooks/`](notebooks/) | Experiment notebooks: YellowRust19 setup, dedup and splits, baseline, controlled experiments, locked test, Ethiopia validation, Kaggle four-class training, final multi-source training (07), unknown-photo check and calibration (08) |
| [`notebooks/phase1_2/`](notebooks/phase1_2/) | Earlier Phase 1 and 2 notebooks: dataset audit, model experiments |
| [`reports/`](reports/) | Research report and Phase 1 & 2 technical report (PDF) |
| [`docs/`](docs/) | [Error analysis](docs/ERROR_ANALYSIS.md), figures (with the script that makes them), screenshots |
| [`web_test/`](web_test/) | Informal test on 39 openly licensed web photos: sources and licences, scores, second-opinion results. The photos are not included; re-download them from the listed URLs |
| `inference_spec_v2.json` | Frozen spec of the v2 model, including its checkpoint SHA-256 |

Not included: model weights, raw datasets, virtual environments and API keys.

## Quick start

Python 3.10 or newer; a CPU is fine. No Node.js is needed to run the app (the built screens are in `app/web_dist/`).

```bash
cd app
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**Get the weights.** They are too large for GitHub (111 MB and 334 MB). Download them from the project Google Drive
folder `My Drive/Wheat_Crop_Analysis/` (ask the authors for access):

| Drive path | Put it at |
|---|---|
| `models/multisource_four_class/convnext_tiny_multisource_four_class_v2/app_export/model_v2.pt` | `app/checkpoints/four_class_v2/model_v2.pt` |
| `models/yellowrust19/convnext_tiny_highres_v1/best_macro_f1.pt` | `app/checkpoints/yellowrust19/best_macro_f1.pt` |
| (optional) Notebook 08 `ood_calibration_v1.npz` | `app/checkpoints/four_class_v2/ood_calibration_v1.npz` |

Then:

```bash
python scripts/verify_checkpoints.py   # checks SHA-256 and metadata before loading
./run_web.sh                           # then open http://localhost:8000
```

**On a phone:** start it with `.venv/bin/uvicorn api.main:app --host 0.0.0.0 --port 8000` and open
`http://<computer-ip>:8000` on a phone on the same Wi-Fi. Only on a network you trust: there is no login.

**Optional chat and second opinion.** Copy `app/.env.example` to `app/.env` and add a Groq API key. `.env` is
git-ignored; never commit it.

**Changing the screens** needs Node 20+ (`cd app/frontend && npm install && npm run build`); see
[`app/README.md`](app/README.md#change-the-screens). The earlier Streamlit version of the app is in the git history
(commit `fcc552f`).

## Reproduce the numbers

```bash
cd app
python -m pytest -q tests                                     # 66 checks, no checkpoints needed
python scripts/verify_checkpoints.py                         # checkpoint hashes and metadata
# app vs notebook scores: scripts/parity_check.py, see app/docs/PARITY_CHECK.md (50/50 classes matched)
python scripts/ood_web_eval.py --web ../web_test              # unknown-photo check on the web photos
python ../docs/figures/make_figures.py                        # figures in docs/figures/ (needs matplotlib)
```

The locked test and leave-one-source-out numbers come from Notebook 07 (run once on a Colab T4). The app only
reproduces them; nothing is retuned on test data.

## Limitations and responsible use

- **Not a diagnosis.** The model has seen four public datasets. On photos from new sources its accuracy drops to
  about 0.5 to 0.76, and it is confidently wrong more often than its scores suggest.
- **Small external tests.** The web-photo test has 35 photos, several from the same observation, so per-class figures
  are rough.
- **Labels are borderline in places.** Some web labels (for example Septoria nodorum vs Septoria tritici) are hard to
  separate from a photo alone.
- **Privacy.** Photos are processed in memory and not stored. The chat receives only a text summary. The vision
  second opinion sends a downscaled copy of the photo to Groq, and only when the user presses its
  button.
- **Data licences.** The datasets are not redistributed. Each has its own licence (below). Several web photos are
  CC BY-NC, so the figures that show them are for non-commercial use with attribution
  (see [`web_test/web_images.csv`](web_test/web_images.csv)).

## Data and acknowledgements

Datasets: Kaggle `kushagra3204/wheat-plant-diseases`; Kaggle `tolgahayit/yellowrust19-yellow-rust-disease-in-wheat`
(used with the original authors' permission); Kaggle `olyadgetch/wheat-leaf-dataset` (Ethiopia); and the John Innes
Centre wheat disease images on Zenodo. Check each source's licence before reuse; no commercial rights are assumed.
The sample gallery in `app/sample_images/` comes from the Kaggle and YellowRust19 test splits. Web photos are credited individually in
`web_test/web_images.csv`.
