# Error analysis: where the four-class model goes wrong, and why

This page looks at the mistakes of the app's four-class model (ConvNeXt-Tiny **v2**: healthy / yellow rust /
Septoria / other wheat condition) and at what the app's safeguards catch. Every number comes from files in this
repository: `app/README.md` (locked tests, leave-one-source-out runs, calibration), `web_test/web_images.csv`
(photo labels and sources) and `web_test/vision_web_eval.csv` (per-photo answers of v2 and of the vision second
opinion). No model weight or threshold was tuned on the web photos (see section 7 for one prompt change).

## 1. Summary

- **On photos like its training data, v2 is very accurate** (0.956 to 0.988 on the four locked source test sets).
- **On photos from a source it has never seen, it is much weaker:** 0.50 and 0.76 when a whole dataset is left out of
  training, and 0.49 (17/35) on public web photos.
- **Most mistakes are one kind of mistake:** a diseased or healthy leaf called **"other wheat condition"**, usually with
  a confident score. Of 35 web photos, v2 called 24 "other"; only 10 really were.
- **The "not sure" rule does not catch these.** It never triggered on the web photos: 15 of the 18 wrong answers
  scored 0.90 or more.
- **The vision second opinion does.** It disagreed with v2 on 14 of v2's 18 mistakes and on none of its 17 correct
  answers (35 photos).

The main source of error is **domain shift**: differences in camera, framing, background and lighting between the
training datasets and real-world photos, not the diseases themselves.

## 2. Where v2 is right: photos like its training data

Locked test accuracy, scored once after training (`app/README.md`, "How good is it?"):

| Test set | Photos | v2 accuracy | v1 accuracy (same photos) |
|---|---|---|---|
| Kaggle wheat plant diseases | 2,387 | 0.979 | 0.982 |
| YellowRust19 | 817 | 0.956 | 0.010 |
| Ethiopia wheat leaf | 82 | 0.988 | 0.000 |
| John Innes Centre (Zenodo) | 74 | 0.973 | 0.730 |

These test splits come from the same four datasets the model was trained on. They show the model learned each
dataset well. They do not show how it does on a new farm.

Per-class confusion matrices for these locked tests were not saved in the notebooks, so none are shown here.

## 3. Where it fails: photos from new sources

| Check | Photos | v2 accuracy |
|---|---|---|
| Ethiopia left out of training, then tested on it | 82 | 0.500 |
| John Innes left out of training, then tested on it | 74 | 0.757 |
| Public web photos (near-copies of training photos removed) | 35 | 0.486 |
| Public web photos, with the whole-photo leaf scan | 35 | 0.514 |

Calibration tells the same story. Scores are well calibrated on the source tests (expected calibration error, ECE,
0.01 to 0.02) but overconfident on web photos (ECE 0.48).

![Confusion matrices on 35 web photos](figures/web_confusion.png)

Per class, 35 web photos:

| True class | Photos | v2 correct | v2 called it "other" | Vision second opinion correct |
|---|---|---|---|---|
| Healthy | 7 | 4 | 3 | 7 |
| Yellow rust | 9 | 4 | 5 | 7 |
| Septoria | 9 | 1 | 8 | 8 |
| Other | 10 | 8 | (correct) | 9 |
| **All** | **35** | **17 (49%)** | **16 of 25 non-"other" photos** | **31 (89%)** |

The 39-photo set includes 4 near-copies of training images. On it, v2 gets 21/39 and the vision model 34/39.

## 4. Failure gallery

Six representative mistakes. A green frame means the vision second opinion had the right class and the app showed
a warning. An amber frame means both models made the same mistake. The reasons describe what each photo shows. They
are observations, not a proof of what the network attends to.

![Six representative mistakes](figures/failure_gallery.png)

| Photo | True | v2 (score) | Second opinion | What the photo shows |
|---|---|---|---|---|
| sep_05 | Septoria | Other (0.99) | Septoria, warning | Close-up: two lesions with black pycnidia fill the frame |
| yr_06 | Yellow rust | Other (0.99) | Yellow rust, warning | Macro of one pustule stripe; no whole leaf or background |
| hea_02 | Healthy | Other (0.96) | Healthy, warning | Young plant, several leaves, concrete background |
| oth_08 | Other (powdery mildew) | Healthy (0.64) | Other, warning | Soft-focus macro of mildew threads; leaf mostly green |
| yr_03 | Yellow rust | Other (0.90) | Other (brown rust), no warning | Leaf held in a hand, dense orange pustules |
| oth_12 | Other (Septoria nodorum) | Septoria (0.98) | Septoria, no warning | Septoria nodorum blotch, a look-alike of the Septoria (tritici) class |

Photo credits: sep_05 and yr_06 © Pavel Šinkyřík (CC BY-NC); hea_02 © Andra Temruk (CC BY-NC); oth_08 © Henry Van T.
Cotter (CC BY); yr_03 © Dávid Horváth (CC BY); oth_12 Lucky K. Mehra et al. (public domain). All via iNaturalist or
Wikimedia Commons; full sources in `web_test/web_images.csv`.

## 5. Patterns

1. **"Other" is the fallback class.** v2 put 24 of 35 web photos in "other wheat condition". Unfamiliar photos land
   there, so its 8/10 on true "other" photos is partly luck, not skill.
2. **Close-ups and detached leaves fail most.** Septoria is the worst class (1/9). Its photos are close-ups of one or
   two lesions (sep_05, 06, 08, 09) or single leaves held in a hand or laid on fabric (sep_03, 04, 10). The
   yellow-rust misses yr_06 and yr_07 are macros of pustules.
   The whole-photo leaf scan cannot help here, because there is no leaf to find. It changed only one answer (yr_08, a
   field photo).
3. **Confident when wrong.** The median top score was 0.987 for wrong answers and 0.991 for right ones, so the score
   alone cannot separate them. "Not sure" (top score below 0.30) never triggered.
4. **Look-alike labels.** oth_12 (Septoria nodorum blotch) is labelled "other", but it looks very much like the
   Septoria tritici class. Both models called it Septoria. yr_02 (stripe rust on emmer wheat, older lesions) and yr_03
   were called brown (leaf) rust by the vision model. These cases are hard even for people working from a photo alone.
5. **Repeated sources.** 6 of the 10 yellow-rust photos come from one iNaturalist observation, and 5 of the 10
   Septoria photos from one photographer, so the per-class numbers move a lot with one photographer's style.

## 6. What the safeguards catch

The optional vision second opinion (a general vision model on Groq, sent the photo only when the user presses the
button) is compared with v2. The app shows green when they agree and amber when they disagree.

35 web photos:

| | Second opinion agrees (green) | Second opinion disagrees (amber) | Total |
|---|---|---|---|
| **v2 right** | 17 | 0 (no false warnings) | 17 |
| **v2 wrong** | 4 (same wrong answer) | **14 (caught)** | 18 |
| **Total** | 21 | 14 | 35 |

- **Caught:** 14 of v2's 18 mistakes (78%). In all 14, the vision model had the right class.
- **False warnings:** 0 of 17 on the 35 photos; 1 of 21 on all 39 (sep_01, which the vision model called brown rust).
- **Green is reliable, not perfect:** when both agree, the shared answer is right in 17 of 21 cases (81%).
- **The 4 shared mistakes:** yr_02 and yr_03 (yellow rust called brown rust or "other"), sep_02 (Septoria called spot
  blotch or "other") and oth_12 (Septoria nodorum called Septoria).
- The vision model never answered "can't tell". All 5 of its wrong answers on the 39 photos were given with medium
  confidence. It never said "high" when wrong, but 5 cases are too few to rely on.

Other safeguards in the app:
- the photo-quality warnings;
- the whole-photo leaf scan (+1 correct answer on the web photos);
- the optional unknown-photo check (Notebook 08), which flags photos whose features are far from the training photos.

## 7. Limits of this analysis

- **Small sample.** 35 photos (39 with near-copies), several from the same observation. One photo moves a
  per-class figure by 10 percentage points or more.
- **The vision model may have seen these photos.** They are public web photos, so they may be in the vision model's
  own training data, and its accuracy here may be optimistic. A fair test needs fresh field photos that were never
  posted online.
- **Labels come from the photo source** (iNaturalist identifications, Commons descriptions), not from a lab test.
  A few are borderline (oth_12, yr_02).
- **One run.** The vision model was asked once per photo at temperature 0.2. Answers can vary between runs.
- **One prompt change was not independent of these photos.** The second opinion's yellow-vs-brown-rust wording was
  added after an earlier run on these photos had trouble with leaf rust. Treat its leaf-rust results (oth_01 to oth_05)
  as optimistic. The change also made it lean towards "brown rust" on some yellow-rust photos (yr_02, yr_03).

## 8. How to reproduce

```bash
# figures for this page (needs matplotlib + pillow; photos from web_test/web_images.csv URLs in web_test/images/)
python docs/figures/make_figures.py

# v2 + vision second opinion on the web photos (needs GROQ_API_KEY; about 2.5k tokens per photo,
# the free tier allows ~200k tokens a day). --cached-only re-uses saved answers and makes no requests.
cd app && python scripts/vision_web_eval.py --web ../web_test --gap 25

# unknown-photo check on the web photos (needs the Notebook 08 file)
cd app && python scripts/ood_web_eval.py --web ../web_test
```

`vision_web_eval.py` and the second opinion itself currently live in the India preview build and are not yet merged
into `app/`. The results it produced are in `web_test/vision_web_eval.csv` and `web_test/VISION_WEB_EVAL.md`.
