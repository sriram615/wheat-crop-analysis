"""Make the figures used in docs/ERROR_ANALYSIS.md and the README.

    python docs/figures/make_figures.py          # needs matplotlib and pillow

Inputs (all in the repo except the photos):
  web_test/vision_web_eval.csv   per-photo v2 and vision-model answers (scripts/vision_web_eval.py)
  web_test/web_images.csv        sources, licences, authors
  web_test/images/               the web photos (not in git; re-download from web_images.csv)
Outputs: docs/figures/*.png
"""
import csv
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402
from PIL import Image, ImageOps  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "figures"
WEB = ROOT / "web_test"
CLASSES = ["healthy", "yellow_rust", "septoria", "other_wheat_condition"]
SHORT = {"healthy": "Healthy", "yellow_rust": "Yellow rust", "septoria": "Septoria",
         "other_wheat_condition": "Other"}
NEAR_DUPLICATES = {"yr_01", "sep_01", "oth_02", "oth_09"}  # near-copies of training images (Notebook 07)
INK, MUTED, GRID = "#1f2933", "#52606d", "#d9e2ec"
GREEN, AMBER, BLUE = "#2f855a", "#b7791f", "#2b6cb0"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
                     "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED})


def rows():
    out = []
    for r in csv.DictReader(open(WEB / "vision_web_eval.csv", encoding="utf-8")):
        stem = "_".join(r["image"].split("_")[:2])
        r["near_duplicate"] = stem in NEAR_DUPLICATES
        out.append(r)
    return out


def confusion(rs, key):
    m = [[0] * 4 for _ in CLASSES]
    for r in rs:
        m[CLASSES.index(r["expected"])][CLASSES.index(r[key])] += 1
    return m


def plot_confusion(ax, m, title, color):
    import numpy as np
    a = np.array(m, dtype=float)
    norm = a / a.sum(axis=1, keepdims=True)
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("c", ["#ffffff", color])
    ax.imshow(norm, cmap=cmap, vmin=0, vmax=1)
    for i in range(4):
        for j in range(4):
            v = int(a[i, j])
            ax.text(j, i, str(v) if v else "·", ha="center", va="center", fontsize=12,
                    color="white" if norm[i, j] > 0.55 else INK, fontweight="bold" if i == j else "normal")
    labels = [SHORT[c] for c in CLASSES]
    ax.set_xticks(range(4), labels)
    ax.set_yticks(range(4), [f"{lab} ({int(a[i].sum())})" for i, lab in enumerate(labels)])
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True class (photos)")
    correct = int(sum(a[i, i] for i in range(4)))
    ax.set_title(f"{title}\n{correct}/{int(a.sum())} correct", fontsize=11, loc="left", color=INK)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)


def confusion_figures(rs):
    clean = [r for r in rs if not r["near_duplicate"]]
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4))
    plot_confusion(axes[0], confusion(clean, "cnn_label"), "App's model (ConvNeXt-Tiny v2)", BLUE)
    plot_confusion(axes[1], confusion(clean, "vision_label"), "Vision second opinion (Groq, qwen3.8-27b)", GREEN)
    fig.suptitle("35 web photos the models never trained on (near-duplicates of training images left out)",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT / "web_confusion.png", dpi=160)
    plt.close(fig)


GALLERY = [
    # (file stem, one-line reason; reasons describe what the photo and its label show)
    ("sep_05_inat83157290p0", "Close-up: two lesions fill the frame, little of the rest of the leaf is visible"),
    ("yr_06_inat168490492p2", "Macro of a single pustule stripe: no whole leaf or background in view"),
    ("hea_02_inat401413486p0", "Young plant with several leaves on a concrete background"),
    ("oth_08_inat109197234p2", "Soft-focus macro of mildew threads; the leaf itself is mostly green"),
    ("yr_03_inat155626617p0", "Leaf held in a hand, dense orange pustules; the second opinion read them as brown rust"),
    ("oth_12_commons", "Septoria nodorum blotch, a look-alike of the Septoria (tritici) class"),
]


def gallery(rs):
    by = {Path(r["image"]).stem: r for r in rs}
    meta = {Path(r["file"]).stem: r for r in csv.DictReader(open(WEB / "web_images.csv", encoding="utf-8"))}
    fig, axes = plt.subplots(2, 3, figsize=(12, 9.2))
    for ax, (stem, reason) in zip(axes.flat, GALLERY):
        r, m = by[stem], meta[stem]
        img = ImageOps.exif_transpose(Image.open(WEB / m["file"])).convert("RGB")
        img = ImageOps.fit(img, (600, 450), Image.LANCZOS)
        ax.imshow(img)
        ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
        vis_ok = r["vision_label"] == r["expected"]
        ax.set_title(stem.split("_inat")[0].replace("_commons", ""), loc="left", fontsize=11, fontweight="bold")
        txt = (f"True: {SHORT[r['expected']]}\n"
               f"v2: {SHORT[r['cnn_label']]} ({float(r['cnn_top_score']):.2f})  ✗\n"
               f"Second opinion: {SHORT[r['vision_label']]}  {'✓' if vis_ok else '✗'}"
               f"  ({'warning shown' if r['verdict'] == 'disagree' else 'agreed, no warning'})\n"
               f"{textwrap.fill(reason, 62)}\n"
               f"Photo: {m['author'].split(',')[0].replace('(c) ', '© ')}, {m['license']}")
        ax.text(0, -0.04, txt, transform=ax.transAxes, va="top", fontsize=8.6, color=INK, wrap=True,
                linespacing=1.45)
        ax.add_patch(FancyBboxPatch((0, 0), 1, 1, transform=ax.transAxes, boxstyle="square,pad=0",
                                    fill=False, ec=GREEN if vis_ok else AMBER, lw=3))
    fig.suptitle("Six representative mistakes of the app's model on web photos "
                 "(green frame: the second opinion had the right class)", x=0.01, ha="left",
                 fontsize=12, fontweight="bold")
    fig.subplots_adjust(left=0.02, right=0.98, top=0.93, bottom=0.14, wspace=0.08, hspace=0.72)
    fig.savefig(OUT / "failure_gallery.png", dpi=130)
    plt.close(fig)


def architecture():
    fig, ax = plt.subplots(figsize=(13, 7.4))
    ax.set_xlim(0, 13); ax.set_ylim(-0.2, 7.45); ax.axis("off")

    def box(x, y, w, h, title, sub="", color=BLUE, dashed=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                    fc=color + "14", ec=color, lw=1.6, ls="--" if dashed else "-"))
        ax.text(x + w / 2, y + h - 0.28, title, ha="center", va="top", fontsize=10.5, fontweight="bold")
        if sub:
            ax.text(x + w / 2, y + h - 0.62, sub, ha="center", va="top", fontsize=8.6, color=MUTED,
                    linespacing=1.4)

    def arrow(x1, y1, x2, y2, dashed=False, color=MUTED, both=False):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="<|-|>" if both else "-|>",
                                     mutation_scale=13, color=color, lw=1.4, ls="--" if dashed else "-"))

    # Top row: what the user touches and the web layer
    ty, th = 5.25, 1.3
    box(0.15, ty, 2.2, th, "Phone or browser", "take or choose a photo\nhttp://localhost:8000")
    box(2.85, ty, 2.75, th, "React screens", "app/web_dist\nEnglish, Hindi, Punjabi")
    box(6.1, ty, 2.55, th, "FastAPI backend", "app/api\nruns on this computer")
    box(9.15, ty, 3.7, th, "Chat (optional)", "Groq language model; gets a text\nsummary of the result, never the photo",
        color=GREEN, dashed=True)
    arrow(2.35, ty + th / 2, 2.85, ty + th / 2, both=True)
    arrow(5.6, ty + th / 2, 6.1, ty + th / 2, both=True)
    arrow(8.65, ty + th / 2, 9.15, ty + th / 2, dashed=True, color=GREEN, both=True)
    arrow(7.375, ty, 7.375, 4.72)

    # wheat_app: how a photo is scored
    ax.add_patch(FancyBboxPatch((0.05, -0.1), 12.9, 4.82, boxstyle="round,pad=0.02,rounding_size=0.15",
                                fc="none", ec=GRID, lw=1.4))
    ax.text(0.2, 4.5, "wheat_app/  (the model code, same steps as the notebooks)", fontsize=9.5,
            color=MUTED, fontweight="bold")
    y, h = 2.45, 1.75
    box(0.15, y, 1.55, h, "Photo", "from the\nscreen")
    box(2.05, y, 1.85, h, "Photo check", "EXIF rotate, crop\nquality warnings\nupload limits")
    box(4.25, y, 1.75, h, "Preprocess", "letterbox to\n320 × 320\nImageNet norm")
    box(6.35, y, 1.95, h, "ConvNeXt-Tiny v2", "4 classes: healthy,\nyellow rust, Septoria,\nother condition")
    box(8.65, y, 1.95, h, "Calibration", "temperature scaling\nsays \"not sure\"\nif not confident")
    box(10.95, y, 1.9, h, "Result + advice", "class, how sure\nwhat to do (EN/HI/PA)\nGrad-CAM, PDF, CSV")
    for x1, x2 in [(1.7, 2.05), (3.9, 4.25), (6.0, 6.35), (8.3, 8.65), (10.6, 10.95)]:
        arrow(x1, y + h / 2, x2, y + h / 2)

    box(6.35, 0.25, 4.25, 1.5, "Optional extras", "unknown-photo check · whole-photo leaf scan\n"
        "YellowRust19 host-response category (6 classes)", color=MUTED, dashed=True)
    arrow(7.3, y, 7.3, 1.75, dashed=True)
    arrow(10.6, 1.0, 11.9, y, dashed=True)

    box(2.05, 0.25, 3.95, 1.5, "AI second opinion (optional)",
        "general vision model on Groq; photo sent\nonly when tapped → agree / disagree flag",
        color=GREEN, dashed=True)
    arrow(2.9, y, 2.9, 1.75, dashed=True)
    ax.plot([4.0, 4.0, 12.45, 12.45], [0.25, 0.05, 0.05, 1.0], color=GREEN, lw=1.4, ls="--")
    ax.add_patch(FancyArrowPatch((12.45, 1.0), (12.45, y), arrowstyle="-|>", mutation_scale=13, color=GREEN,
                                 lw=1.4, ls="--"))
    ax.text(12.38, 0.55, "flag shown\nnext to result", fontsize=8.2, color=GREEN, va="center", ha="right")

    ax.text(0.15, 7.15, "How the app works", fontsize=13, fontweight="bold")
    ax.text(0.15, 6.8, "Solid: always runs.  Dashed: optional.  Green: sent to Groq, only when the user asks.",
            fontsize=9, color=MUTED)
    fig.savefig(OUT / "architecture.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    rs = rows()
    confusion_figures(rs)
    architecture()
    if (WEB / "images").exists():
        gallery(rs)
    else:
        print("web_test/images not found: skipped failure_gallery.png")
    print("written to", OUT)
