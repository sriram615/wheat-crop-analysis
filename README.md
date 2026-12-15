# Wheat Crop Analysis

**A wheat leaf disease screening tool that is honest about when it might be wrong.**

A university research project. ConvNeXt-Tiny models classify wheat leaf photos as healthy, yellow (stripe) rust,
Septoria or another wheat condition. A Streamlit app scores new photos with the saved checkpoints, explains each
answer and warns when the answer should not be trusted.

> **Research prototype, not a diagnostic tool.** App outputs are model estimates. Confirm any disease with a local
> agriculture expert before acting on it. See [Limitations and responsible use](#limitations-and-responsible-use).

| Results dashboard | Whole-photo leaf scan | Score many photos | Ask about a result |
|---|---|---|---|
| ![Home dashboard](docs/screenshots/home_dashboard.jpg) | ![Leaf scan](docs/screenshots/leaf_scan.jpg) | ![Batch scoring](docs/screenshots/batch.jpg) | ![Chat](docs/screenshots/chat.jpg) |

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
| **Vision second opinion** (preview build) | A general vision model looks at the same photo on request; the app shows green if it agrees, amber if not | Flagged **14 of 18** v2 mistakes on 35 web photos, with **0 false warnings in 17** correct answers (1 in 21 on all 39) |

When v2 and the second opinion agree, the shared answer was right in 17 of 21 cases (81%) on the 35 web photos.
These are public photos the vision model may have seen during its own training, so treat its numbers as optimistic.

## Features

Implemented in `app/` (Streamlit):
- **Score one photo:** calibrated scores for all four classes, Grad-CAM heatmap, crop and rotate, photo-quality
  check, optional YellowRust19 host-response category, one-page **PDF result card** with the checkpoint hashes.
- **Score many photos:** up to 100 at once, filterable table, **CSV** or **ZIP** export (CSV, README, PDF cards,
  heatmaps).
- **Home dashboard:** the results above as charts, sample leaves to try, limits and dataset credits.
- **Ask about this result (optional):** a Groq-hosted chat that sees only a text summary of the result, never the
  photo.
- **Checks:** SHA-256 and metadata check of every checkpoint before loading; 52 checkpoint-free tests; parity check
  against the notebook's own predictions (50/50 classes matched).

In preview builds, not yet merged into `app/`:
- **India edition:** English, Hindi and Punjabi interface; "what to do" advice for each class, every tip cited to an
  Indian public source (ICAR-IIWBR and others); Kisan Call Centre helpline (1800-180-1551); and the vision second
  opinion above.
- **Web app:** a FastAPI + React front end that uses the same `wheat_app/` code, so its scores are identical.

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
| [`app/`](app/) | Streamlit app, tests and scripts. Full guide: [`app/README.md`](app/README.md) |
| [`notebooks/`](notebooks/) | Experiment notebooks: YellowRust19 setup, dedup and splits, baseline, controlled experiments, locked test, Ethiopia validation, Kaggle four-class training, final multi-source training (07), unknown-photo check and calibration (08) |
| [`notebooks/phase1_2/`](notebooks/phase1_2/) | Earlier Phase 1 and 2 notebooks: dataset audit, model experiments |
| [`reports/`](reports/) | Research report and Phase 1 & 2 technical report (PDF) |
| [`docs/`](docs/) | [Error analysis](docs/ERROR_ANALYSIS.md), figures (with the script that makes them), screenshots |
| [`web_test/`](web_test/) | Informal test on 39 openly licensed web photos: sources and licences, scores, second-opinion results. The photos are not included; re-download them from the listed URLs |
| `inference_spec_v2.json` | Frozen spec of the v2 model, including its checkpoint SHA-256 |

Not included: model weights, raw datasets, virtual environments and API keys.

## Quick start

Python 3.10 or newer; a CPU is fine.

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
streamlit run streamlit_app.py
```

**Optional chat.** Copy `app/.env.example` to `app/.env` and add a Groq API key. `.env` is git-ignored; never commit
it.

## Reproduce the numbers

```bash
cd app
python -m pytest -q tests                                     # 52 checks, no checkpoints needed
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
  second opinion (preview build) sends a downscaled copy of the photo to Groq, and only when the user presses its
  button.
- **Data licences.** The datasets are not redistributed. Each has its own licence (below). Several web photos are
  CC BY-NC, so the figures that show them are for non-commercial use with attribution
  (see [`web_test/web_images.csv`](web_test/web_images.csv)).

## Data and acknowledgements

Datasets: Kaggle `kushagra3204/wheat-plant-diseases`; Kaggle `tolgahayit/yellowrust19-yellow-rust-disease-in-wheat`
(used with the original authors' permission); Kaggle `olyadgetch/wheat-leaf-dataset` (Ethiopia); and the John Innes
Centre wheat disease images on Zenodo. Check each source's licence before reuse; no commercial rights are assumed.
The sample gallery in `app/sample_images/` comes from the Kaggle and YellowRust19 test splits. The leaf-scan
screenshot shows an iNaturalist photo by Pavel Šinkyřík (CC BY-NC). Web photos are credited individually in
`web_test/web_images.csv`.
