# Parity check, four-class model v2 (6 Dec 2026)

**Result: the app reproduces Notebook 07.** On 50 images that the notebook scored in its locked
tests, the app's predicted class matched the notebook's 50/50 times. The median largest score
difference per image was 0.00001; 49 of 50 images differed by less than 0.002.

## Checkpoint
| File | Bytes | SHA-256 | Check |
|---|---|---|---|
| `model_v2.pt` (NB07 app export) | 111,359,235 | `fa76670141957af3ebc8d018e55b823bf53030a733967c6d20ccc2d1e5db21b7` | matches `inference_spec_v2.json`; run id, classes, image size 320, temperature 0.6034, threshold 0.30, epoch 6 and head shape all match |

`scripts/verify_checkpoints.py` passed for both models (the YellowRust19 checkpoint is unchanged
and still matches `06b9a789…68b9`).

## Images and reference scores
| Set | Images | Notebook reference |
|---|---|---|
| Web photos (`web_test/images`) | 35 | `predictions_v2_external_web_photos_v1.csv` |
| App sample gallery, Kaggle | 9 of 10 (septoria_466 was dropped from v2 evaluation as a cross-source near duplicate) | `predictions_v2_test_kaggle.csv` |
| App sample gallery, YellowRust19 | 6 | `predictions_v2_test_yellowrust19.csv` |

Reference scores are NB07's calibrated scores, softmax(logits / 0.6034), from GPU fp16 inference.
The app runs fp32 on CPU and repeats the notebook's image-cache step in memory. Per-image results:
`parity_results_v2_2026-12-06.csv`. Run it again with:

```bash
python scripts/parity_check.py --images DIR --csv a.csv,b.csv,c.csv --out docs/parity_results.csv
```

## The one larger difference
`oth_08` (powdery mildew photo, wrongly called healthy by both): notebook 0.669, app 0.644. This
is an uncertain image where fp16 rounding matters more, and the notebook read a Drive copy of the
file that was about 5.8 KB larger than the local copy (metadata added on upload). The class is the
same. Nothing was changed because of it.

## Worth knowing for the demo (not used to change anything)
- The YellowRust19 "Immune" sample (`RAW/RAW/0/904.jpg`) is called yellow rust at 0.53 by v2; the
  notebook gives the same. Immune leaves were the hardest healthy group for v2.
- `brown_rust_test_15` scores 0.59 "other", the least confident gallery image.
- The two v1 0.88-rule examples from the 5 Dec check no longer apply: v2 has no such rule.

The YellowRust19 six-class model and its preprocessing are unchanged since the 5 Dec check
(`PARITY_CHECK_v1_2026-12-05.md`: 6/6 matched).
