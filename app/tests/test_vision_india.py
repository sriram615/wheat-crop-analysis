import sys
import types

from PIL import Image

from wheat_app import advice, chat, i18n, vision

CLASSES = ["healthy", "yellow_rust", "septoria", "other_wheat_condition"]


def test_every_string_and_advice_has_all_languages():
    for key, entry in i18n.S.items():
        assert set(entry) == set(i18n.LANGS), key
    for label in CLASSES + [None]:
        for lang in i18n.LANGS:
            b = advice.advice_for(label, lang)
            assert b["what"] and b["do"]
            en = advice.advice_for(label, "en")
            assert len(b["do"]) == len(en["do"]) and len(b["prevent"]) == len(en["prevent"])
            assert all(src in advice.SOURCES for _, s in b["do"] + b["prevent"] for src in s)
            assert advice.sources_used(b)[-1] == advice.SOURCES["kcc"] or advice.SOURCES["kcc"] in advice.sources_used(b)
    assert advice.KCC_NUMBER in advice.HELPLINE["hi"] and advice.KCC_NUMBER in advice.HELPLINE["pa"]


def test_doses_only_for_yellow_rust():
    for label in ["septoria", "healthy", "other_wheat_condition"]:
        assert "ml" not in advice.as_text(label)
    assert "1 ml per litre" in advice.as_text("yellow_rust")


def test_class_names_and_t():
    assert i18n.class_name("yellow_rust", "en") == "Yellow (stripe) rust"
    assert i18n.class_name("yellow_rust", "hi").startswith("पीला रतुआ")
    assert "{" not in i18n.t("so_privacy", "pa", kb=50, model="m")


def test_prepare_image_downscales():
    big = Image.new("RGB", (4000, 3000), (120, 160, 60))
    jpg = vision.prepare_image(big)
    with Image.open(__import__("io").BytesIO(jpg)) as im:
        assert max(im.size) == vision.MAX_SIDE and im.format == "JPEG"


def test_parse_reply_tolerant():
    op = vision.parse_reply('```json\n{"label": "Stripe rust", "confidence": "HIGH", "what_i_see": "stripes"}\n```')
    assert op.label == "yellow_rust" and op.confidence == "high"
    assert vision.parse_reply("I cannot tell").label == "unclear"
    op = vision.parse_reply('{"label":"other_wheat_condition","confidence":"medium","other_name":"brown rust"}')
    assert op.other_name == "brown rust"
    assert vision.parse_reply('{"label":"banana","confidence":"x"}').confidence == "low"


def test_compare():
    op = vision.VisionOpinion("septoria", "high", "")
    assert vision.compare("septoria", op) == "agree"
    assert vision.compare("yellow_rust", op) == "disagree"
    assert vision.compare(None, op) == "unclear"
    assert vision.compare("healthy", vision.VisionOpinion("unclear", "low", "")) == "unclear"


def _fake_groq(seen, fail_json=False):
    class BadRequest(Exception):
        pass

    class Msg:
        content = '{"label":"yellow_rust","confidence":"medium","what_i_see":"पीली धारियाँ"}'

    class Client:
        def __init__(self, **kw): self.chat = self; self.completions = self

        def create(self, **kw):
            seen.append(kw)
            if fail_json and "response_format" in kw:
                raise BadRequest()
            return types.SimpleNamespace(choices=[types.SimpleNamespace(message=Msg())])

    return types.SimpleNamespace(Groq=Client, BadRequestError=BadRequest,
                                 AuthenticationError=type("A", (Exception,), {}), RateLimitError=type("R", (Exception,), {}),
                                 APIConnectionError=type("C", (Exception,), {}), APIStatusError=type("S", (Exception,), {}))


def test_ask_sends_image_and_language(monkeypatch):
    seen = []
    monkeypatch.setitem(sys.modules, "groq", _fake_groq(seen))
    op = vision.ask(Image.new("RGB", (300, 200)), "k", "hi")
    assert op.label == "yellow_rust" and len(seen) == 1
    content = seen[0]["messages"][0]["content"]
    assert content[1]["image_url"]["url"].startswith("data:image/jpeg;base64,")
    assert "Hindi" in content[0]["text"] and seen[0]["response_format"] == {"type": "json_object"}


def test_ask_falls_back_without_json_mode(monkeypatch):
    seen = []
    monkeypatch.setitem(sys.modules, "groq", _fake_groq(seen, fail_json=True))
    assert vision.ask(Image.new("RGB", (64, 64)), "k").label == "yellow_rust"
    assert len(seen) == 2 and "response_format" not in seen[1]


def test_chat_language_and_india_prompt():
    msgs = chat.build_messages("ctx", [], "pa")
    assert "Punjabi" in msgs[0]["content"] and "1800-180-1551" in msgs[0]["content"]
    assert "Always answer in" not in chat.build_messages("ctx", [])[0]["content"]
