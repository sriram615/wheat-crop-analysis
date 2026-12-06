# Web wheat leaf images: outside-the-training-data test (5 Dec 2026)

**Result: the four-class model fails on these photos.** It calls almost everything "other wheat condition".
This is a small, informal check, not a benchmark. No model, threshold or app code was changed.

## Setup
- 39 openly licensed wheat leaf photos (10 Wikimedia Commons, 29 iNaturalist; PD / CC0 / CC BY / CC BY-SA / CC BY-NC).
  Sources, licences, authors and how each label was known: `web_images.csv`. Thumbnails: `contact_sheet.jpg`.
- Expected labels: yellow rust 10, Septoria 10, healthy 7, other 12 (5 leaf rust, 3 powdery mildew, 3 tan spot, 1 Septoria nodorum blotch).
- Scored with the project app (`app/scripts/predict_cli.py --yr19`), CPU fp32, with the hash-verified checkpoints
  (four-class `6173798a…94eb`, YellowRust19 `06b9a789…68b9`). Raw scores: `predictions.csv`.

## Four-class model
Accuracy 16/39 = 0.41, macro-F1 0.31. Policy label and plain top-score label were identical for every image.

| expected \ predicted | healthy | yellow rust | Septoria | other |
|---|---|---|---|---|
| healthy (7) | 4 | 0 | 0 | 3 |
| yellow rust (10) | 0 | **0** | 1 | 9 |
| Septoria (10) | 0 | 0 | **0** | 10 |
| other (12) | 0 | 0 | 0 | 12 |

- Recall: healthy 4/7, yellow rust 0/10, Septoria 0/10, other 12/12. The 12/12 for "other" is not real skill:
  36 of 39 images were called "other", most with a score of 0.97 or more.
- Yellow rust: 0/10 reached the 0.88 threshold; 0/10 had yellow rust as the top score. Highest was yr_10 (0.47).
  Even yr_06 and yr_07, close-ups of bright orange pustules, scored "other" at 0.997.
- Most confident wrong calls: sep_02, sep_05, yr_02 (other 1.000), sep_04/07/08/09, yr_03, hea_01 (other ≥ 0.997).
- Same pattern as earlier: the model flagged 0/6 YellowRust19 strips as yellow rust, and Ethiopia specificity was 0.195.

## YellowRust19 six-class model
It only makes sense on yellow rust leaves. On the 10 yellow rust photos it said R 6, MS 2, S 1, Immune 1.
It also gives a confident-looking category to Septoria, healthy and other leaves (mostly "R"), because it has no "not yellow rust" option.
Only yr_06, yr_07 and yr_09 run left to right as the model expects. Treat these categories as not meaningful here.

## Interpretation
The four-class model scored macro-F1 0.950 on its own Kaggle test split. On web photos it does not tell the diseases apart
and falls back to "other wheat condition". The likely cause is that these photos look different from the Kaggle training images
(source, camera, framing, resolution, backgrounds), so it learned dataset-specific cues rather than lesion appearance.
The sample is small and partly repeated (6 of 10 yellow rust photos come from one iNaturalist observation), so the exact
numbers are rough, but 0/20 on yellow rust plus Septoria is a clear signal. This supports keeping the "research prototype"
wording and reporting cross-source generalisation as a main limitation.
