"""Optional "second opinion" from a general vision-language model hosted by Groq.

This is NOT part of the four-class model and does not change its scores. The photo (a downscaled JPEG)
is sent to Groq only when the user presses the button. The answer is mapped onto the app's four classes
so the page can say whether the two agree. Same key as the chat (GROQ_API_KEY).
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
from dataclasses import dataclass, field

from PIL import Image

from .chat import ChatUnavailable, read_env_file
from .i18n import LLM_LANGUAGE

# Groq vision model, Dec 2026 (Llama 4 Scout was shut down on 17 Jul 2026). Override with WHEAT_VISION_MODEL.
DEFAULT_MODEL = "qwen/qwen3.8-27b"
MAX_SIDE = 1024        # px; keeps uploads small on slow connections, enough detail for leaf lesions
JPEG_QUALITY = 85
LABELS = ("healthy", "yellow_rust", "septoria", "other_wheat_condition", "unclear", "not_wheat")
CONFIDENCES = ("low", "medium", "high")

PROMPT = """You are a careful wheat plant pathologist giving a second opinion on ONE photo for a farmer in India.
Decide which of these fits the photo best:
- "healthy": a wheat leaf with no visible disease
- "yellow_rust": yellow (stripe) rust, small yellow powdery pustules lined up in long stripes along the veins.
  Do NOT confuse with brown (leaf) rust: round orange-brown pustules scattered randomly, not in stripes,
  which counts as "other_wheat_condition" with other_name "brown (leaf) rust"
- "septoria": Septoria tritici blotch, brown blotches with tiny black dots (pycnidia)
- "other_wheat_condition": a wheat leaf with some other problem (brown or black rust, powdery mildew, spot blotch,
  leaf blight, pest damage, nutrient deficiency, etc.)
- "unclear": you cannot tell from this photo (blurry, too far, too dark, leaf too small)
- "not_wheat": the photo does not show wheat
Be honest: if you are unsure, say "unclear" or use low confidence. Do not guess a disease you cannot see.
Reply with ONLY a JSON object, no other text:
{"label": one of the six labels above,
 "confidence": "low" | "medium" | "high",
 "other_name": the likely name if label is "other_wheat_condition", else "",
 "what_i_see": one or two short, simple sentences in LANGUAGE describing the visible signs}"""


@dataclass
class VisionOpinion:
    label: str
    confidence: str
    what_i_see: str
    other_name: str = ""
    model: str = ""
    raw: str = field(default="", repr=False)


def model_name() -> str:
    return os.environ.get("WHEAT_VISION_MODEL") or read_env_file().get("WHEAT_VISION_MODEL") or DEFAULT_MODEL


def prepare_image(img: Image.Image, max_side: int = MAX_SIDE, quality: int = JPEG_QUALITY) -> bytes:
    """Downscaled RGB JPEG of the photo as shown (already rotated/cropped)."""
    im = img.convert("RGB")
    if max(im.size) > max_side:
        im = im.copy()
        im.thumbnail((max_side, max_side), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=quality, optimize=True)
    return buf.getvalue()


def build_messages(jpeg: bytes, lang: str = "en") -> list[dict]:
    b64 = base64.b64encode(jpeg).decode("ascii")
    text = PROMPT.replace("LANGUAGE", LLM_LANGUAGE.get(lang, "English"))
    return [{"role": "user", "content": [
        {"type": "text", "text": text},
        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
    ]}]


def parse_reply(text: str, model: str = "") -> VisionOpinion:
    """Read the model's JSON (tolerates code fences or text around it). Unknown labels become 'unclear'."""
    data = {}
    if text:
        cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
        m = re.search(r"\{.*\}", cleaned, flags=re.S)
        if m:
            try:
                data = json.loads(m.group(0))
            except json.JSONDecodeError:
                data = {}
    label = str(data.get("label", "")).strip().lower().replace(" ", "_").replace("-", "_")
    aliases = {"stripe_rust": "yellow_rust", "yellowrust": "yellow_rust", "other": "other_wheat_condition",
               "septoria_tritici_blotch": "septoria", "not_a_wheat_leaf": "not_wheat"}
    label = aliases.get(label, label)
    if label not in LABELS:
        label = "unclear"
    conf = str(data.get("confidence", "low")).strip().lower()
    if conf not in CONFIDENCES:
        conf = "low"
    return VisionOpinion(
        label=label, confidence=conf,
        what_i_see=str(data.get("what_i_see", "")).strip()[:600],
        other_name=str(data.get("other_name", "") or "").strip()[:80] if label == "other_wheat_condition" else "",
        model=model, raw=text or "",
    )


def ask(img: Image.Image, api_key: str, lang: str = "en") -> VisionOpinion:
    """One request to Groq. Raises ChatUnavailable with a message safe to show."""
    try:
        import groq
    except ImportError as exc:
        raise ChatUnavailable("The 'groq' package is not installed (pip install groq).") from exc
    model = model_name()
    client = groq.Groq(api_key=api_key, timeout=60, max_retries=1)
    messages = build_messages(prepare_image(img), lang)
    base = dict(model=model, messages=messages, temperature=0.2, max_completion_tokens=1024)
    # JSON mode with hidden reasoning (Groq requires parsed/hidden reasoning with JSON mode on Qwen 3.8);
    # if the model or account refuses those options, retry once as a plain request.
    attempts = [dict(response_format={"type": "json_object"}, reasoning_effort="low", reasoning_format="hidden"), {}]
    try:
        for i, extra in enumerate(attempts):
            try:
                out = client.chat.completions.create(**base, **extra)
                return parse_reply(out.choices[0].message.content or "", model)
            except groq.BadRequestError:
                if i == len(attempts) - 1:
                    raise
    except groq.AuthenticationError as exc:
        raise ChatUnavailable("The Groq API key was rejected. Check GROQ_API_KEY.") from exc
    except groq.RateLimitError as exc:
        raise ChatUnavailable("Groq's free limit was reached. Wait a minute and try again.") from exc
    except groq.APIConnectionError as exc:
        raise ChatUnavailable("Could not reach Groq. Check the internet connection.") from exc
    except groq.APIStatusError as exc:
        raise ChatUnavailable(f"Groq returned an error ({exc.status_code}) for model {model}.") from exc
    raise ChatUnavailable("No answer from the vision model.")


def compare(cnn_label: str | None, opinion: VisionOpinion) -> str:
    """'agree', 'disagree' or 'unclear'. cnn_label None means the app withheld its estimate."""
    if cnn_label is None or opinion.label in ("unclear", "not_wheat"):
        return "unclear"
    return "agree" if cnn_label == opinion.label else "disagree"


def context_line(opinion: VisionOpinion, verdict: str) -> str:
    """One line for the chat so it knows about the second opinion."""
    extra = f", possibly {opinion.other_name}" if opinion.other_name else ""
    return (f"Second opinion from a general vision model ({opinion.model}, saw the photo): {opinion.label}{extra}, "
            f"says confidence {opinion.confidence}; comparison with the app's estimate: {verdict}. "
            f"It said: {opinion.what_i_see}")
