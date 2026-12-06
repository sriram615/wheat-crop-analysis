# Wheat Crop Analysis

University research project: classifying wheat leaf diseases from photos with ConvNeXt-Tiny models,
plus a Streamlit research-prototype app that scores new photos with the saved checkpoints.

> **Research prototype, not a diagnostic tool.** App outputs are model estimates. See the limits below.

## What is in this repository

| Path | What it is |
|---|---|
| `app/` | Streamlit app (Home dashboard, score one photo, score many photos, PDF result card, whole-photo leaf scan, Grad-CAM heatmaps, optional Groq-hosted chat). Full guide: [`app/README.md`](app/README.md) |
| `notebooks/` | Experiment notebooks: YellowRust19 setup, dedup and splits, ConvNeXt baseline, controlled experiments, locked test, Ethiopia external validation, Kaggle four-class training, final multi-source four-class training (07), unknown-photo check and calibration (08) |
| `*.ipynb` (top level) | Earlier consolidated notebooks: Phase 1 dataset audit and model experiments |
| `Wheat Crop Analysis — Phase 1 & 2 Technical Report.pdf`, `reports/` | Technical and research reports |
| `inference_spec_v2.json` | Frozen spec of the four-class v2 model: class order, preprocessing, temperature, checkpoint SHA-256 |
| `web_test/` | Informal test on openly licensed web photos: sources and licences (`web_images.csv`), scores, summary. The photos themselves are not included; re-download them from the listed URLs |

Not included: model weights, raw datasets, virtual environments and API keys.

## Models

- **Four-class screen (v2):** healthy / yellow (stripe) rust / Septoria / other wheat condition.
  ConvNeXt-Tiny trained in Notebook 07 on four public datasets (Kaggle wheat plant diseases,
  YellowRust19, Ethiopia wheat leaf, John Innes Centre / Zenodo). Temperature-scaled scores
  (T = 0.603) and a "not sure" rule below 0.30.
- **YellowRust19 category:** the six YellowRust19 host-response categories (Immune, R, MR, MR-MS, MS, S),
  896x128 input. This is a dataset-specific category, not a disease percentage.

## Results

Locked test accuracy of the four-class model (v1 on the same images in brackets):

| Test set | v2 | v1 |
|---|---|---|
| Kaggle (2,387 images) | 0.979 | 0.982 |
| YellowRust19 (817) | 0.956 | 0.010 |
| Ethiopia (82) | 0.988 | 0.000 |
| John Innes Centre, Zenodo (74) | 0.973 | 0.730 |
| Web photos (35) | 0.486 | 0.371 |

YellowRust19 six-category model, locked test (817 images): accuracy 0.747, macro-F1 0.688.

How far this generalises: the four source test sets come from the same datasets used for training.
With a dataset left out of training, accuracy on it was 0.50 (Ethiopia) and 0.76 (John Innes), and on
35 web photos it was 0.49 (0.51 with the whole-photo leaf scan). Scores are well calibrated on the
source tests (ECE 0.01 to 0.02) but overconfident on web photos (ECE 0.48). The model is a reproducible
prototype, not a dependable field diagnostic.

## Run the app

Python 3.10 or newer, CPU is fine.

```bash
cd app
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**Get the weights.** They are too large for GitHub (111 MB and 334 MB). Download them from the project
Google Drive folder `My Drive/Wheat_Crop_Analysis/` (ask the authors for access):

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

**Optional chat.** Copy `app/.env.example` to `app/.env` and add a Groq API key. `.env` is git-ignored;
never commit it. Only a text summary of the result is sent to Groq, never the photo.

**Tests** (no checkpoints needed):

```bash
python -m pytest -q tests
```

## Data and licences

The datasets are not redistributed here. Sources: Kaggle `kushagra3204/wheat-plant-diseases`,
Kaggle `tolgahayit/yellowrust19-yellow-rust-disease-in-wheat` (used with the original authors'
permission), Kaggle `olyadgetch/wheat-leaf-dataset` (Ethiopia), and the John Innes Centre wheat
disease images on Zenodo. Check each source's licence before reuse; no commercial rights are assumed.
The small sample gallery in `app/sample_images/` comes from the Kaggle and YellowRust19 test splits.
