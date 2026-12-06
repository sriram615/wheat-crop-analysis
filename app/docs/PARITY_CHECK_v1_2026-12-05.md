# Parity check with the real checkpoints (5 Dec 2026)

**Result: the app reproduces the notebooks.** On 16 images from the notebooks' own test splits,
the app's top class matched the notebook's top class 16/16 times, and the largest difference in any
class score was 0.0015 (notebooks ran fp16 on a GPU; the app runs fp32 on CPU).

## Checkpoints used
| File | Bytes | SHA-256 | Check |
|---|---|---|---|
| four-class `best_val_macro_f1.pt` | 235,211,896 | `6173798aab02aae524d79c1b704e23e81f071756951f56ad94c9a2a932c694eb` | first recorded hash; run id, classes, image size, epoch 6, split hash all match |
| YellowRust19 `best_macro_f1.pt` | 334,145,202 | `06b9a789e8d474068454369a2cf409f12b960f87c24597873e1b7d9730bf68b9` | matches the locked-test record |

## Images
10 four-class test images (2 healthy, 2 yellow rust, 2 Septoria, 4 "other", including the two
cases where yellow rust scored highest but below 0.88) and 6 YellowRust19 test images (one per
category), downloaded one file at a time from the public Kaggle datasets. Reference scores come from
`kaggle_test_predictions.csv` (NB06) and `test_predictions.csv` (NB04) in Drive. Per-image results:
`parity_results_2026-12-05.csv`. Three of the "PNG" files are really JPEG data; the app reads
the content, so they load correctly.

## Threshold policy
Both override cases behave as NB06 cell 12 defines: brown_rust_test_15 (yellow rust 0.693) and
leaf_blight_412 (yellow rust 0.827) are top-scored as yellow rust but reported as "other wheat
condition", which is their true label. Only 2 images, so this is a behaviour check, not evidence
about the policy's accuracy.

## Observation worth reporting (not used to change anything)
The four-class model did **not** flag yellow rust on any of the 6 YellowRust19 leaf-strip images,
including a heavily rusted "S" leaf (other wheat condition 0.958, yellow rust 0.038). The two
sources look very different (field photos vs. flat-bed leaf strips on a dark background), so the
four-class screen should not be assumed to transfer to YellowRust19-style images. This is 6 images,
not an evaluation; it supports keeping the two outputs separate rather than chaining them.

Re-run: `python scripts/parity_check.py --samples SAMPLE_DIR --kaggle-csv ... --yr19-csv ...`
