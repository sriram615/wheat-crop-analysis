# Wheat Crop Analysis

Take a photo of a wheat leaf and the app tells you whether it looks **healthy**, has **yellow (stripe) rust**,
**Septoria**, or **another wheat condition**, and says what to do next. Results and advice are in English, Hindi
and Punjabi.

> University research prototype, not a diagnosis. Confirm any disease with your KVK or an agronomist.

![Result for a yellow rust leaf](docs/screenshots/react/02_result.jpg)

| Start screen | On a phone, in Hindi | Scores and heatmap |
|---|---|---|
| ![Start screen](docs/screenshots/react/01_start.jpg) | ![Phone, Hindi](docs/screenshots/react/04_phone_hindi.jpg) | ![Advanced details](docs/screenshots/react/03_advanced_heatmap.jpg) |

| Many photos at once | Results dashboard |
|---|---|
| ![Many photos](docs/screenshots/react/05_batch.jpg) | ![Results dashboard](docs/screenshots/react/06_results_dashboard.jpg) |

## How to run

1. **Get the two model files** (too big for GitHub) from the project Google Drive folder
   `My Drive/Wheat_Crop_Analysis/` (ask the authors for access):

   | Drive path | Put it at |
   |---|---|
   | `models/multisource_four_class/convnext_tiny_multisource_four_class_v2/app_export/model_v2.pt` | `app/checkpoints/four_class_v2/model_v2.pt` |
   | `models/yellowrust19/convnext_tiny_highres_v1/best_macro_f1.pt` | `app/checkpoints/yellowrust19/best_macro_f1.pt` |

2. **Install and start** (Python 3.10 or newer, a normal CPU is fine, no Node.js needed):

   ```bash
   cd app
   python -m venv .venv
   source .venv/bin/activate          # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ./run_web.sh
   ```

3. Open **http://localhost:8000**.

- **Chat and AI second opinion (optional):** copy `app/.env.example` to `app/.env` and add a Groq API key.
- **On a phone:** start with `.venv/bin/uvicorn api.main:app --host 0.0.0.0 --port 8000` and open
  `http://<computer-ip>:8000` on the same Wi-Fi (only on a network you trust).

## Results

The first model (v1) was trained on one dataset. The final model (v2) was trained on four. Accuracy on each
dataset's held-out test photos:

| Test photos from | v1 | v2 |
|---|---|---|
| Kaggle (2,387) | 0.982 | 0.979 |
| YellowRust19 (817) | 0.010 | 0.956 |
| Ethiopia (82) | 0.000 | 0.988 |
| John Innes Centre (74) | 0.730 | 0.973 |

- **Photos from the web** (35, never used in training): v1 got 37% right, v2 gets 49%.
- **Unknown-photo check** (optional): on those web photos, wrong answers given with 90%+ confidence drop from
  15 to 0, and the app is right on 56% of the photos it still answers. It holds back about 3% of normal photos
  (more on the John Innes field photos, about 13%).
- **AI second opinion:** on the same web photos it caught 14 of the model's 18 mistakes.

## Limitations

- Much weaker on photos that don't look like its training photos (49% on web photos).
- Not tested in real fields.
- Always confirm with your Krishi Vigyan Kendra (KVK) or an agronomist before spraying.

## How it works

![How the app works](docs/figures/architecture.png)

The screens run in your browser or phone and send the photo to a small FastAPI backend on the same computer.
The backend checks the photo, scores it with the ConvNeXt-Tiny v2 model, says "not sure" when it isn't confident
enough, and returns the result with advice. Only the optional chat and AI second opinion send anything to Groq,
and only when you ask.

## Project layout

```
app/api/          FastAPI backend: runs the models
app/frontend/     React source (only needed to change the screens)
app/web_dist/     built screens that the app serves
app/wheat_app/    model code: scoring, heatmaps, advice, languages
app/tests/        tests
notebooks/        training and evaluation notebooks
docs/             error analysis, figures, screenshots
reports/          project reports (PDF)
```

The earlier Streamlit version of the app is in the git history (commit `fcc552f`).

More detail: [app guide](app/README.md) · [error analysis](docs/ERROR_ANALYSIS.md) · [reports](reports/)

## Tests

66 tests, no model files needed:

```bash
cd app && .venv/bin/python -m pytest -q tests
```

## Credits

- Kaggle `kushagra3204/wheat-plant-diseases`
- Kaggle `tolgahayit/yellowrust19-yellow-rust-disease-in-wheat` (used with the original authors' permission)
- Kaggle `olyadgetch/wheat-leaf-dataset` (Ethiopia)
- John Innes Centre wheat disease images on Zenodo

Check each source's licence before reuse; no commercial rights are assumed. Sample images in `app/sample_images/`
come from the Kaggle and YellowRust19 test splits. Web photos are credited in `web_test/web_images.csv`.
