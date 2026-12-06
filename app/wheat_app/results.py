"""Reported results shown on the Home dashboard.

Copied by hand from reports/v2/RESULTS_v2_from_colab.md (Notebook 07 run, 6 Dec 2026) and the
YellowRust19 locked test. Nothing here is computed by the app; tests/test_home.py checks the
numbers against that report's text so they cannot drift silently.
"""

# Locked test, same images for both models. (test set, images, v1 accuracy, v2 accuracy, v2 macro-F1)
LOCKED_TEST = [
    ("Kaggle", 2387, 0.982, 0.979, 0.944),
    ("YellowRust19", 817, 0.010, 0.956, 0.788),
    ("Ethiopia", 82, 0.000, 0.988, 0.988),
    ("John Innes (Zenodo)", 74, 0.730, 0.973, 0.975),
    ("Web photos", 35, 0.371, 0.486, 0.484),
]
# Unweighted mean of the four source test sets (as in the report).
MEAN_SOURCE_TESTS = {"images": 3360, "v1_accuracy": 0.430, "v2_accuracy": 0.974, "v2_ece": 0.017}
WEB_ECE = 0.477

# Leave-one-source-out: the source was never seen in training.
LEAVE_ONE_OUT = [
    ("Ethiopia", 82, 0.500),
    ("John Innes (Zenodo)", 74, 0.757),
]

# Training split image counts per source and class (after cross-source de-duplication).
TRAIN_COUNTS = {
    "Kaggle": {"Healthy": 607, "Yellow rust": 591, "Septoria": 745, "Other": 6704},
    "YellowRust19": {"Healthy": 142, "Yellow rust": 3650, "Septoria": 0, "Other": 0},
    "John Innes (Zenodo)": {"Healthy": 79, "Yellow rust": 153, "Septoria": 223, "Other": 183},
    "Ethiopia": {"Healthy": 67, "Yellow rust": 134, "Septoria": 60, "Other": 0},
}

# Web photos per class, v2 (35 photos after removing 4 near-duplicates of training images).
WEB_BY_CLASS = [
    ("Yellow rust", 4, 9, "Close-up pustule shots still called 'other'"),
    ("Septoria", 1, 9, "Most called 'other' (look like tan spot or leaf blight)"),
    ("Healthy", 4, 7, "Whole-plant shots called 'other'"),
    ("Other", 9, 10, "A Septoria nodorum look-alike was called Septoria"),
]

YR19_TEST = {"images": 817, "accuracy": 0.747, "macro_f1": 0.688, "ethiopia_specificity": 0.195}

DATASETS = [
    ("Kaggle wheat-plant-diseases", "kushagra3204/wheat-plant-diseases", "CC0 (provenance unknown)"),
    ("YellowRust19", "tolgahayit/yellowrust19-yellow-rust-disease-in-wheat, Haymana/Ankara, Türkiye", "Unknown; author permission reported"),
    ("Ethiopia wheat disease set", "Ethiopian field images", "© original authors"),
    ("John Innes Centre", "Zenodo", "CC BY 4.0"),
]


def train_total() -> int:
    return sum(sum(c.values()) for c in TRAIN_COUNTS.values())
