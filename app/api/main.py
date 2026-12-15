"""FastAPI backend for the React frontend.

It only wraps the existing wheat_app modules, so every score is computed by exactly the same code
as the scripts and tests (and so matches the notebooks). Nothing is trained here.

Run from the app folder:
    .venv/bin/uvicorn api.main:app --host 127.0.0.1 --port 8000

Photos are kept in memory only (the last few results, for the heatmap, PDF, chat and second-opinion
calls) and are never written to disk.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import threading
import time
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps
from pydantic import BaseModel, Field

from wheat_app import results as R
from wheat_app.adjust import Adjustment, apply, landscape_rotation, to_png_bytes
from wheat_app.config import APP_DIR, load_config, load_spec
from wheat_app.gradcam import gradcam, overlay
from wheat_app.models import CheckpointError, load_model
from wheat_app.ood import OODError, load_ood
from wheat_app.preprocessing import UploadError, load_upload, model_input
from wheat_app.report import LIMITS_TEXT, result_card
from wheat_app.scoring import ImageResult, build_zip, result_row, rows_to_csv, score_files, score_image, status_label
from wheat_app import chat, leafscan

try:  # added by the vision / India update; the API still runs without it
    from wheat_app import advice, i18n, vision
except ImportError:  # pragma: no cover
    advice = i18n = vision = None

SPEC = load_spec()
CFG = load_config()
FOUR = SPEC["models"]["four_class"]
YR = SPEC["models"]["yr19_severity"]
MAX_BYTES = CFG.max_upload_mb * 1024 * 1024
MAX_BATCH_FILES = 100
KEEP_RESULTS = 6       # single-photo results kept in memory
KEEP_BATCHES = 2
WEB_DIST = APP_DIR / "web_dist"

PROTOTYPE_WARNING = (
    "Research prototype, not a diagnosis. Results are estimates from models trained on public image datasets "
    "for a university project. They have not been validated in the field or across regions. Confirm any "
    "suspected disease with an agronomist or plant pathologist."
)

app = FastAPI(title="Wheat Crop Analysis API", version="1.0")


# ------------------------------------------------------------------ models (loaded once, lazily)
class _Models:
    def __init__(self):
        self.lock = threading.Lock()
        self.four = self.four_err = self.yr = self.yr_err = self.ood = self.ood_err = None
        self._tried_four = self._tried_yr = False

    def get_four(self):
        with self.lock:
            if not self._tried_four:
                self._tried_four = True
                try:
                    self.four = load_model("four_class", SPEC, CFG.four_class_checkpoint, CFG.four_class_sha256)
                except (CheckpointError, OSError, ValueError, KeyError) as exc:
                    self.four_err = str(exc)
                if self.four is not None:
                    try:
                        self.ood = load_ood(CFG.ood_calibration, self.four.sha256)
                    except (OODError, OSError, KeyError, ValueError) as exc:
                        self.ood_err = str(exc)
                else:
                    self.ood_err = "the four-class model is not loaded"
            return self.four

    def get_yr(self):
        with self.lock:
            if not self._tried_yr:
                self._tried_yr = True
                try:
                    self.yr = load_model("yr19_severity", SPEC, CFG.yr19_checkpoint, YR["checkpoint_sha256"])
                except (CheckpointError, OSError, ValueError, KeyError) as exc:
                    self.yr_err = str(exc)
            return self.yr


MODELS = _Models()
SCORE_LOCK = threading.Lock()  # torch on a 2-core Mac: one scoring job at a time keeps it responsive


# ------------------------------------------------------------------ helpers
def b64png(im: Optional[Image.Image], max_side: Optional[int] = None) -> Optional[str]:
    if im is None:
        return None
    if max_side and max(im.size) > max_side:
        im = im.copy()
        im.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def b64jpeg(im: Optional[Image.Image], max_side: int = 1024, quality: int = 88) -> Optional[str]:
    if im is None:
        return None
    im = im.convert("RGB")
    if max(im.size) > max_side:
        im = im.copy()
        im.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=quality)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def lang_ok(lang: str) -> str:
    return lang if i18n is not None and lang in i18n.LANGS else "en"


def class_name(label: Optional[str], lang: str, four=None) -> Optional[str]:
    if label is None:
        return None
    if i18n is not None:
        return i18n.class_name(label, lang)
    return four.display_names[label] if four else label


def scores_list(lm, probs) -> list[dict]:
    return [{"name": n, "display": lm.display_names[n], "score": float(p)} for n, p in zip(lm.class_names, probs)]


@dataclass
class Stored:
    id: str
    name: str
    img: object                 # LoadedImage (after any crop/rotate)
    res: ImageResult
    adjusted: bool
    yr_on: bool
    final_label: Optional[str]
    vision: Optional[tuple] = None   # (VisionOpinion, verdict)
    created: float = field(default_factory=time.time)


RESULTS: "OrderedDict[str, Stored]" = OrderedDict()
RESULTS_LOCK = threading.Lock()


def remember(s: Stored):
    with RESULTS_LOCK:
        RESULTS[s.id] = s
        while len(RESULTS) > KEEP_RESULTS:
            RESULTS.popitem(last=False)


def recall(rid: str) -> Stored:
    with RESULTS_LOCK:
        s = RESULTS.get(rid)
    if s is None:
        raise HTTPException(404, "This result is no longer in memory. Please score the photo again.")
    return s


def samples() -> list[dict]:
    m = CFG.sample_images_dir / "manifest.json"
    if not m.is_file():
        return []
    items = json.loads(m.read_text())["images"]
    return [i for i in items if (CFG.sample_images_dir / i["file"]).is_file()]


def sample_path(file: str) -> Path:
    allowed = {i["file"] for i in samples()}
    if file not in allowed:
        raise HTTPException(404, "Unknown sample")
    return CFG.sample_images_dir / file


# ------------------------------------------------------------------ status, dashboard, text
@app.get("/api/status")
def status():
    four = MODELS.get_four()
    yr_loaded = MODELS.yr is not None
    return {
        "app": "Wheat Crop Analysis",
        "warning": PROTOTYPE_WARNING,
        "four_class": {
            "loaded": four is not None, "error": MODELS.four_err,
            "run_id": FOUR.get("run_id"), "best_epoch": getattr(four, "best_epoch", None),
            "temperature": FOUR.get("softmax_temperature"), "not_sure_below": FOUR.get("low_confidence_threshold"),
            "classes": scores_list(four, [0] * len(four.class_names)) if four else [],
            "warnings": list(getattr(four, "warnings", []) or []),
        },
        "yr19": {"loaded": yr_loaded, "tried": MODELS._tried_yr, "error": MODELS.yr_err, "run_id": YR.get("run_id")},
        "ood": {"on": MODELS.ood is not None, "error": MODELS.ood_err,
                "method": getattr(MODELS.ood, "method", None), "T_shift": getattr(MODELS.ood, "T_shift", None)},
        "chat": {"available": bool(chat.get_api_key()), "model": chat.model_name()},
        "vision": {"available": vision is not None and bool(chat.get_api_key()),
                   "model": vision.model_name() if vision else None},
        "max_upload_mb": CFG.max_upload_mb, "max_batch_files": MAX_BATCH_FILES,
    }


@app.get("/api/dashboard")
def dashboard():
    return {
        "locked_test": [dict(zip(["set", "images", "v1", "v2", "v2_macro_f1"], r)) for r in R.LOCKED_TEST],
        "mean_source_tests": R.MEAN_SOURCE_TESTS, "web_ece": R.WEB_ECE,
        "leave_one_out": [dict(zip(["set", "images", "accuracy"], r)) for r in R.LEAVE_ONE_OUT],
        "train_counts": R.TRAIN_COUNTS, "train_total": R.train_total(),
        "web_by_class": [dict(zip(["cls", "correct", "photos", "note"], r)) for r in R.WEB_BY_CLASS],
        "yr19_test": R.YR19_TEST,
        "datasets": [dict(zip(["name", "source", "licence"], r)) for r in R.DATASETS],
        "limits": LIMITS_TEXT,
        "four_class": {"run_id": FOUR.get("run_id"), "temperature": FOUR.get("softmax_temperature"),
                       "not_sure_below": FOUR.get("low_confidence_threshold")},
        "yr19": {"run_id": YR.get("run_id")},
    }


@app.get("/api/i18n")
def i18n_table():
    if i18n is None:
        return {"langs": {"en": "English"}, "strings": {}, "classes": {}}
    return {"langs": i18n.LANGS, "strings": i18n.S, "classes": i18n.CLASS_NAMES}


def advice_payload(label: Optional[str], lang: str) -> Optional[dict]:
    if advice is None:
        return None
    block = advice.advice_for(label, lang)
    return {
        "label": label, "what": block["what"],
        "do": [text for text, _ in block["do"]], "prevent": [text for text, _ in block["prevent"]],
        "helpline": advice.HELPLINE.get(lang, advice.HELPLINE["en"]), "kcc_number": advice.KCC_NUMBER,
        "sources": [{"name": n, "url": u} for n, u in advice.sources_used(block)],
    }


@app.get("/api/advice")
def get_advice(label: Optional[str] = None, lang: str = "en"):
    a = advice_payload(label or None, lang_ok(lang))
    if a is None:
        raise HTTPException(404, "Advice is not installed in this version of the app.")
    return a


@app.get("/api/samples")
def list_samples():
    return [{"file": i["file"], "group": i["group"], "label": i["dataset_label"],
             "url": f"/api/samples/image?file={i['file']}", "thumb": f"/api/samples/thumb?file={i['file']}"}
            for i in samples()]


@app.get("/api/samples/image")
def sample_image(file: str):
    return FileResponse(sample_path(file))


@app.get("/api/samples/thumb")
def sample_thumb(file: str):
    p = sample_path(file)
    with Image.open(p) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        im = ImageOps.pad(im, (900, 130), color=(40, 40, 40)) if im.width > 3 * im.height else ImageOps.fit(im, (320, 320))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)
    return Response(buf.getvalue(), media_type="image/jpeg", headers={"Cache-Control": "max-age=86400"})


# ------------------------------------------------------------------ single photo
def _read_source(file: Optional[UploadFile], sample: Optional[str]) -> tuple[bytes, str, Optional[str]]:
    if file is not None:
        data = file.file.read(MAX_BYTES + 1)
        return data, file.filename or "upload", None
    if sample:
        p = sample_path(sample)
        return p.read_bytes(), p.name, sample
    raise HTTPException(400, "Send a photo or pick a sample.")


def build_payload(s: Stored, four, yr, lang: str) -> dict:
    res, img = s.res, s.img
    q = res.quality
    out: dict = {
        "id": s.id, "name": s.name, "adjusted": s.adjusted,
        "image": {"width": img.width, "height": img.height, "format": img.format,
                  "src": b64jpeg(img.oriented, 1280)},
        "quality": None if q is None else {
            "ok": q.ok, "warnings": list(q.warnings), "blur": q.blur_score, "brightness": q.brightness,
            "contrast": q.contrast, "clipped": q.clipped_fraction},
        "four": None, "scan": None, "yr19": None, "advice": None,
    }
    if four is not None and res.decision is not None:
        d, sf = res.decision, res.safety
        if sf is not None and sf["status"] == "unfamiliar":
            state = "unfamiliar"
        elif (sf is not None and sf["status"] == "not_sure") or d["not_sure"]:
            state = "not_sure"
        else:
            state = "answered"
        out["four"] = {
            "state": state, "label": d["label"], "display": four.display_names[d["label"]],
            "local": class_name(d["label"], lang, four),
            "top_score": float(sf["shift_top"] if sf is not None else d["top_score"]),
            "threshold": float(sf["not_sure_threshold_shift"] if sf is not None else d["threshold"]),
            "scores": scores_list(four, sf["shift_probs"] if sf is not None else res.four_probs),
            "familiar_scores": scores_list(four, res.four_probs) if sf is not None else None,
            "safety": None if sf is None else {
                "T_shift": float(sf["T_shift"]), "ood_score": float(sf["ood_score"]),
                "ood_threshold": float(sf["ood_threshold"])},
            "preview": b64png(res.four_preview), "heatmap": b64png(res.four_overlay),
            "grid": f"{four.width // 32}x{four.height // 32}", "input": f"{four.width}x{four.height}",
        }
    if res.scan is not None and four is not None:
        sr = res.scan
        out["scan"] = {
            "label": sr.label, "display": four.display_names[sr.label], "local": class_name(sr.label, lang, four),
            "changed": bool(sr.changed), "reason": sr.reason, "pieces": sr.n_pieces,
            "piece_counts": {four.display_names[k]: int(v) for k, v in sr.piece_counts.items()},
            "strong": {k: int(v) for k, v in sr.strong_counts.items()},
            "image": b64jpeg(leafscan.draw_pieces(sr, four.class_names), 1100),
        }
    if s.yr_on:
        if yr is None:
            out["yr19"] = {"error": MODELS.yr_err or "not loaded"}
        else:
            out["yr19"] = {
                "top": res.yr_top, "display": yr.display_names[res.yr_top],
                "scores": scores_list(yr, res.yr_probs),
                "preview": b64png(res.yr_preview), "heatmap": b64png(res.yr_overlay),
                "grid": f"{yr.width // 32}x{yr.height // 32}", "input": f"{yr.width}x{yr.height}",
                "four_says_yellow_rust": bool(res.decision and res.decision["label"] == "yellow_rust"
                                              and not res.decision["not_sure"]),
            }
    if res.decision is not None:
        out["final_label"] = s.final_label
        out["advice"] = advice_payload(s.final_label, lang)
    if s.vision is not None:
        out["second_opinion"] = vision_payload(*s.vision, lang)
    return out


@app.post("/api/analyze")
def analyze(
    file: Optional[UploadFile] = File(None), sample: Optional[str] = Form(None),
    yr19: bool = Form(False), heatmaps: bool = Form(True), leaf_scan: bool = Form(False),
    rotate: int = Form(0), crop_left: float = Form(0), crop_right: float = Form(0),
    crop_top: float = Form(0), crop_bottom: float = Form(0), lang: str = Form("en"),
):
    lang = lang_ok(lang)
    data, name, sample_file = _read_source(file, sample)
    try:
        img = load_upload(data, MAX_BYTES)
    except UploadError as exc:
        raise HTTPException(422, str(exc))
    four = MODELS.get_four()
    if four is None:
        raise HTTPException(503, f"The four-class model is not available: {MODELS.four_err}")
    yr = MODELS.get_yr() if yr19 else None
    if rotate not in (0, 90, 180, 270):
        raise HTTPException(422, "rotate must be 0, 90, 180 or 270")
    crops = [max(0.0, min(0.45, float(v))) for v in (crop_left, crop_right, crop_top, crop_bottom)]
    adj = Adjustment(rotate=rotate, left=crops[0], right=crops[1], top=crops[2], bottom=crops[3])
    if not adj.is_identity:
        try:
            img = load_upload(to_png_bytes(apply(img.oriented, adj)), MAX_BYTES)
        except (ValueError, UploadError) as exc:
            raise HTTPException(422, f"That adjustment cannot be used: {exc}")
    with SCORE_LOCK:
        res = score_image(name, img, four, yr, heatmaps=heatmaps, ood=MODELS.ood)
        if leaf_scan and res.decision is not None:
            res.scan = leafscan.scan(img.oriented, four, res.decision["label"])
    sf, d = res.safety, res.decision
    withheld = (sf is not None and sf["status"] in ("unfamiliar", "not_sure")) or d["not_sure"]
    final_label = None if withheld else (res.scan.label if res.scan is not None else d["label"])
    rid = hashlib.sha1(data).hexdigest()[:10] + "-" + uuid.uuid4().hex[:8]
    s = Stored(id=rid, name=(sample_file or name), img=img, res=res, adjusted=not adj.is_identity,
               yr_on=yr19, final_label=final_label)
    remember(s)
    return build_payload(s, four, yr, lang)


@app.get("/api/suggest-rotation")
def suggest_rotation(rid: str):
    s = recall(rid)
    return {"rotate": landscape_rotation(s.img.oriented)}


class HeatmapReq(BaseModel):
    id: str
    model: str = Field("four", pattern="^(four|yr19)$")
    cls: str


@app.post("/api/heatmap")
def heatmap(req: HeatmapReq):
    s = recall(req.id)
    lm = MODELS.get_four() if req.model == "four" else MODELS.yr
    if lm is None:
        raise HTTPException(503, "Model not loaded")
    if req.cls not in lm.class_names:
        raise HTTPException(422, "Unknown class")
    x, prev = model_input(s.img, lm.width, lm.height, lm.exif_transpose, lm.pipeline)
    with SCORE_LOCK:
        im = overlay(prev, gradcam(lm.model, x, lm.class_names.index(req.cls)))
    return {"heatmap": b64png(im), "preview": b64png(prev)}


@app.get("/api/report/{rid}.pdf")
def report(rid: str):
    s = recall(rid)
    note = "The photo was cropped or rotated in the app before scoring." if s.adjusted else ""
    pdf = result_card(s.res, s.img.oriented, MODELS.four, MODELS.yr if s.yr_on else None, note=note)
    stem = "".join(c if c.isalnum() or c in "-_" else "_" for c in s.name.rsplit(".", 1)[0])[:60]
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="wheat_result_{stem}.pdf"'})


# ------------------------------------------------------------------ second opinion (sends the photo)
def vision_payload(op, verdict, lang):
    return {"label": op.label, "local": class_name(op.label, lang) if op.label in getattr(i18n, "CLASS_NAMES", {}) else op.label,
            "confidence": op.confidence, "what_i_see": op.what_i_see, "other_name": op.other_name,
            "model": op.model, "verdict": verdict}


class VisionReq(BaseModel):
    id: str
    lang: str = "en"


@app.get("/api/vision/preview")
def vision_preview(rid: str):
    if vision is None:
        raise HTTPException(404, "Second opinion is not installed in this version of the app.")
    s = recall(rid)
    return {"kb": len(vision.prepare_image(s.img.oriented)) // 1024, "model": vision.model_name()}


@app.post("/api/vision")
def second_opinion(req: VisionReq):
    if vision is None:
        raise HTTPException(404, "Second opinion is not installed in this version of the app.")
    s = recall(req.id)
    key = chat.get_api_key()
    if not key:
        raise HTTPException(503, "No Groq API key is set. Add GROQ_API_KEY to app/.env and restart.")
    lang = lang_ok(req.lang)
    try:
        op = vision.ask(s.img.oriented, key, lang)
    except chat.ChatUnavailable as exc:
        raise HTTPException(502, str(exc))
    verdict = vision.compare(s.final_label, op)
    s.vision = (op, verdict)
    return vision_payload(op, verdict, lang)


# ------------------------------------------------------------------ chat (text only, streamed)
class ChatMsg(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(max_length=8000)


class ChatReq(BaseModel):
    id: str
    lang: str = "en"
    history: list[ChatMsg]


def chat_context(s: Stored) -> str:
    ctx = chat.result_context(s.res, MODELS.four, MODELS.yr if s.yr_on else None)
    if advice is not None:
        ctx += "\nAdvice shown on the page (Indian sources):\n" + advice.as_text(s.final_label)
    if s.vision is not None and vision is not None:
        ctx += "\n" + vision.context_line(*s.vision)
    return ctx


@app.get("/api/chat/context")
def get_chat_context(rid: str):
    return {"context": chat_context(recall(rid)), "model": chat.model_name()}


@app.post("/api/chat")
def chat_stream(req: ChatReq):
    s = recall(req.id)
    key = chat.get_api_key()
    if not key:
        raise HTTPException(503, "No Groq API key is set. Add GROQ_API_KEY to app/.env and restart.")
    history = [{"role": m.role, "content": m.content[:2000] if m.role == "user" else m.content}
               for m in req.history]
    if not history or history[-1]["role"] != "user":
        raise HTTPException(422, "The last message must be a question.")
    ctx, lang = chat_context(s), lang_ok(req.lang)
    try:
        gen = chat.stream_reply(ctx, history, key, lang)
        first = next(gen, "")
    except chat.ChatUnavailable as exc:
        raise HTTPException(502, str(exc))

    def body():
        yield first
        try:
            for piece in gen:
                yield piece
        except chat.ChatUnavailable as exc:
            yield f"\n\n[Chat stopped: {exc}]"

    return StreamingResponse(body(), media_type="text/plain; charset=utf-8")


# ------------------------------------------------------------------ batch (background job)
@dataclass
class Job:
    id: str
    total: int
    done: int = 0
    current: str = ""
    finished: bool = False
    error: Optional[str] = None
    results: list = field(default_factory=list)
    yr_on: bool = False
    heatmaps: bool = False
    started: datetime = field(default_factory=lambda: datetime.now().astimezone())
    seconds: float = 0.0
    zip_bytes: Optional[bytes] = None


JOBS: "OrderedDict[str, Job]" = OrderedDict()


def _run_job(job: Job, payload, four, yr, heatmaps, leaf_scan):
    t0 = time.time()

    def progress(i, n, name):
        job.done, job.current = i, name

    try:
        with SCORE_LOCK:
            job.results = score_files(payload, four, yr, MAX_BYTES, heatmaps=heatmaps, progress=progress,
                                      ood=MODELS.ood, leaf_scan=leaf_scan)
    except Exception as exc:  # report, don't crash the server
        job.error = str(exc)
    job.seconds = time.time() - t0
    job.finished = True


@app.post("/api/batch")
async def batch_start(files: list[UploadFile] = File(...), yr19: bool = Form(False),
                      heatmaps: bool = Form(False), leaf_scan: bool = Form(False)):
    if len(files) > MAX_BATCH_FILES:
        raise HTTPException(422, f"{len(files)} photos sent. Please score at most {MAX_BATCH_FILES} at a time.")
    four = MODELS.get_four()
    if four is None:
        raise HTTPException(503, f"The four-class model is not available: {MODELS.four_err}")
    yr = MODELS.get_yr() if yr19 else None
    payload = [(f.filename or f"photo_{i + 1}", await f.read(MAX_BYTES + 1)) for i, f in enumerate(files)]
    job = Job(id=uuid.uuid4().hex[:12], total=len(payload), yr_on=yr19, heatmaps=heatmaps)
    JOBS[job.id] = job
    while len(JOBS) > KEEP_BATCHES:
        JOBS.popitem(last=False)
    threading.Thread(target=_run_job, args=(job, payload, four, yr, heatmaps, leaf_scan), daemon=True).start()
    return {"id": job.id, "total": job.total}


def _job(jid: str) -> Job:
    job = JOBS.get(jid)
    if job is None:
        raise HTTPException(404, "This batch is no longer in memory. Please score it again.")
    return job


@app.get("/api/batch/{jid}")
def batch_status(jid: str):
    job = _job(jid)
    out = {"id": job.id, "total": job.total, "done": job.done if not job.finished else job.total,
           "current": job.current, "finished": job.finished, "error": job.error,
           "seconds": round(job.seconds, 1)}
    if job.finished and not job.error:
        four, yr = MODELS.four, (MODELS.yr if job.yr_on else None)
        rows = []
        for r in job.results:
            row = result_row(r, four, yr)
            row["status_label"] = status_label(r, four)
            row["thumb"] = b64jpeg(r.thumb, 160, 80) if r.thumb is not None else None
            rows.append(row)
        out["rows"] = rows
        out["class_names"] = [{"name": n, "display": four.display_names[n]} for n in four.class_names]
    return out


@app.get("/api/batch/{jid}/csv")
def batch_csv(jid: str):
    job = _job(jid)
    if not job.finished:
        raise HTTPException(409, "Still scoring")
    four, yr = MODELS.four, (MODELS.yr if job.yr_on else None)
    data = rows_to_csv([result_row(r, four, yr) for r in job.results])
    stamp = job.started.strftime("%Y%m%d_%H%M")
    return Response(data, media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="wheat_batch_{stamp}.csv"'})


@app.get("/api/batch/{jid}/zip")
def batch_zip(jid: str):
    job = _job(jid)
    if not job.finished:
        raise HTTPException(409, "Still scoring")
    four, yr = MODELS.four, (MODELS.yr if job.yr_on else None)
    if job.zip_bytes is None:
        readme = (
            "Wheat leaf screening, batch results (research prototype)\n"
            f"Created {job.started.strftime('%d %b %Y %H:%M %Z')}, {len(job.results)} photos.\n"
            f"Four-class model {four.run_id}, checkpoint SHA-256 {four.sha256}\n"
            + (f"YellowRust19 model {yr.run_id}, checkpoint SHA-256 {yr.sha256}\n" if yr else "")
            + "\nresults.csv  one row per photo; status is answered / not_sure / unfamiliar; cautious_prob_* are the "
            "shift-aware scores the app shows; prob_* are the scores calibrated on familiar photos, yr19_prob_* the six "
            "YellowRust19 category scores; quality_* are rule-of-thumb photo checks that do not change any score.\n"
            "cards/       one PDF result card per photo.\n"
            + ("heatmaps/    Grad-CAM images (a coarse visual aid, not a lesion map).\n" if job.heatmaps else "")
            + "\n" + LIMITS_TEXT + "\n"
        )
        job.zip_bytes = build_zip(job.results, four, yr, heatmaps=job.heatmaps, cards=True, readme=readme)
    stamp = job.started.strftime("%Y%m%d_%H%M")
    return Response(job.zip_bytes, media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="wheat_batch_{stamp}.zip"'})


# ------------------------------------------------------------------ the built React app
if WEB_DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=WEB_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404)
        f = (WEB_DIST / path).resolve()
        if path and f.is_file() and WEB_DIST.resolve() in f.parents:
            return FileResponse(f)
        return FileResponse(WEB_DIST / "index.html", headers={"Cache-Control": "no-cache"})
