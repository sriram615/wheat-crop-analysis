"""Optional "Ask about this result" chat, answered by a Groq-hosted language model.

Only text is sent: the model's estimate, the advice shown on the page, any second opinion, its scores, the whole-photo scan summary, the
photo-check notes and the documented model limits below, plus the user's questions.
The photo itself is never sent. The key comes from, in order: the GROQ_API_KEY environment
variable, or a .env file in the app folder (GROQ_API_KEY=...). With no key the chat is switched off.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Iterator, Optional

DEFAULT_MODEL = "openai/gpt-oss-120b"   # Groq model (Dec 2026; llama-3.3-70b-versatile was retired); override with WHEAT_CHAT_MODEL
MAX_COMPLETION_TOKENS = 2048              # room for reasoning models' hidden thinking plus the answer
MAX_HISTORY = 12                            # earlier turns kept per conversation

MODEL_LIMITS = """\
About the app and its models (from the project's model card):
- University research prototype, not a diagnostic tool and not agronomic advice.
- Four-class model v2 (ConvNeXt-Tiny, 320x320 input): classes healthy, yellow (stripe) rust, Septoria,
  other wheat condition. Trained on four public datasets (Kaggle wheat plant diseases, YellowRust19 from
  Turkiye, an Ethiopian set, a UK John Innes Centre set). Held-out test accuracy 0.95-0.99 on those sources.
- A source left out of training scored 0.50 (Ethiopia) and 0.76 (John Innes Centre). On 35 general web
  photos accuracy was about 0.49; Septoria web photos were mostly missed (called "other").
- Scores are temperature-calibrated on familiar photos and are overconfident on unfamiliar ones.
  "Not sure" is shown when the top score is below 0.30.
- Whole-photo leaf scan (optional): scores overlapping squares of the photo; reports yellow rust or Septoria
  only if AT LEAST TWO squares score it at 0.70 or more (one strong square is not enough); otherwise the
  normal estimate stands. On web photos it changed 1 of 35 answers (0.49 -> 0.51).
- YellowRust19 model (optional): six host-response categories (Immune, R, MR, MR-MS, MS, S) for yellow rust
  leaf strips only; meaningless for other diseases. Not a severity percentage.
"""

SYSTEM_PROMPT = f"""You help a user of a wheat leaf disease screening app understand one result.
Answer questions about this result, the wheat diseases involved (yellow/stripe rust, Septoria tritici
blotch, other common wheat leaf conditions), what the scores mean, and the model's limits.
Be honest that the result is an estimate from a research prototype: when the scores, the photo check
or the limits give reason for doubt, say so plainly. Never claim to see the photo; you only have the
text summary below. You may give general background on symptoms, spread and commonly used management
practices, but say that decisions about treatment or spraying should be confirmed with a local
agronomist or plant pathologist. Keep answers short (under 150 words unless asked for more), in plain
language. Politely decline questions unrelated to wheat, plant disease or this app.
The user is most likely a farmer or student in India. When you mention management, prefer Indian public
guidance (ICAR-IIWBR Karnal, the Directorate of Plant Protection, state agriculture departments) and point
them to their nearest Krishi Vigyan Kendra (KVK) or the Kisan Call Centre (1800-180-1551, free) for
confirmation. Only give a fungicide dose if it appears in the advice shown on the page below; otherwise say
to ask the KVK. If a second opinion from a vision model is listed below, you may mention whether it agrees,
but do not treat it as more reliable than the app's estimate.

{MODEL_LIMITS}"""


class ChatUnavailable(RuntimeError):
    pass


ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def read_env_file(path: Path = ENV_FILE) -> dict:
    """Minimal .env reader: KEY=value lines, optional 'export ', quotes and # comments."""
    out = {}
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return out
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:]
        k, v = line.split("=", 1)
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
            v = v[1:-1]
        elif " #" in v:
            v = v.split(" #", 1)[0].strip()
        out[k.strip()] = v
    return out


def get_api_key() -> Optional[str]:
    key = os.environ.get("GROQ_API_KEY") or read_env_file().get("GROQ_API_KEY")
    return key.strip() if key else None


def model_name() -> str:
    return os.environ.get("WHEAT_CHAT_MODEL") or read_env_file().get("WHEAT_CHAT_MODEL") or DEFAULT_MODEL


def result_context(res, four, yr=None) -> str:
    """Plain-text summary of one scored photo; the only result data sent to the chat service."""
    lines = []
    if res.decision and four is not None:
        dn = four.display_names
        sf = res.safety
        probs = sf["shift_probs"] if sf is not None else res.four_probs
        status = "estimate given"
        if sf is not None and sf["status"] == "unfamiliar":
            status = "UNFAMILIAR PHOTO - the app withheld its estimate"
        elif (sf is not None and sf["status"] == "not_sure") or res.decision["not_sure"]:
            status = "NOT SURE (no class scored high enough)"
        lines.append(f"Four-class estimate: {dn[res.decision['label']]} ({status}).")
        lines.append("Scores: " + ", ".join(f"{dn[n]} {p:.3f}" for n, p in zip(four.class_names, probs)))
        if sf is not None:
            lines.append(f"Unknown-photo score {sf['ood_score']:.3f} (flag limit {sf['ood_threshold']:.3f}).")
    if res.scan is not None and four is not None:
        s = res.scan
        lines.append(f"Whole-photo leaf scan: {four.display_names[s.label]}"
                     f"{' (changed the estimate)' if s.changed else ' (same as the estimate)'}; {s.n_pieces} pieces; "
                     f"strong yellow rust pieces {s.strong_counts.get('yellow_rust', 0)}, "
                     f"strong Septoria pieces {s.strong_counts.get('septoria', 0)}.")
    if res.yr_top and yr is not None:
        lines.append(f"YellowRust19 category (separate model): {yr.display_names[res.yr_top]}.")
    if res.quality is not None:
        lines.append("Photo check: " + ("no problems" if res.quality.ok else "; ".join(res.quality.warnings)) + ".")
    return "\n".join(lines) or "No result available."


def build_messages(context: str, history: list[dict], lang: str = "en") -> list[dict]:
    system = SYSTEM_PROMPT + "\nThe result being discussed:\n" + context
    if lang != "en":
        from .i18n import LLM_LANGUAGE
        system += (f"\nAlways answer in {LLM_LANGUAGE.get(lang, 'English')}, in simple words a farmer would use, "
                   "unless the user writes in another language. Keep disease and chemical names also in English in brackets.")
    return [{"role": "system", "content": system}] + history[-MAX_HISTORY:]


def stream_reply(context: str, history: list[dict], api_key: str, lang: str = "en") -> Iterator[str]:
    """Yield the answer text as it arrives. Raises ChatUnavailable with a message safe to show."""
    try:
        import groq
    except ImportError as exc:
        raise ChatUnavailable("The 'groq' package is not installed (pip install groq).") from exc
    client = groq.Groq(api_key=api_key, timeout=60, max_retries=1)
    try:
        model = model_name()
        extra = {"reasoning_effort": "low"} if model.startswith("openai/gpt-oss") else {}
        stream = client.chat.completions.create(
            model=model, messages=build_messages(context, history, lang),
            temperature=0.3, max_completion_tokens=MAX_COMPLETION_TOKENS, stream=True, **extra,
        )
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    except groq.AuthenticationError as exc:
        raise ChatUnavailable("The Groq API key was rejected. Check GROQ_API_KEY.") from exc
    except groq.RateLimitError as exc:
        raise ChatUnavailable("Groq's rate limit was reached. Wait a minute and try again.") from exc
    except groq.APIConnectionError as exc:
        raise ChatUnavailable("Could not reach Groq. Check the internet connection.") from exc
    except groq.APIStatusError as exc:
        raise ChatUnavailable(f"Groq returned an error ({exc.status_code}).") from exc
