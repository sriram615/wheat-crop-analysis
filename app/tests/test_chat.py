import sys, types
from wheat_app import chat


def test_no_key_means_off(monkeypatch, tmp_path):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(chat, "ENV_FILE", tmp_path / "missing.env")
    monkeypatch.setattr(chat.read_env_file, "__defaults__", (tmp_path / "missing.env",))
    assert chat.get_api_key() is None


def test_dotenv_file(monkeypatch, tmp_path):
    f = tmp_path / ".env"
    f.write_text('# comment\nexport GROQ_API_KEY="gsk_from_env_file"\nWHEAT_CHAT_MODEL=m1 # note\n')
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("WHEAT_CHAT_MODEL", raising=False)
    monkeypatch.setattr(chat.read_env_file, "__defaults__", (f,))
    assert chat.get_api_key() == "gsk_from_env_file" and chat.model_name() == "m1"


def test_env_key_and_model(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", " gsk_test ")
    monkeypatch.setenv("WHEAT_CHAT_MODEL", "some-model")
    assert chat.get_api_key() == "gsk_test" and chat.model_name() == "some-model"


def test_messages_have_context_and_trim_history():
    hist = [{"role": "user", "content": str(i)} for i in range(30)]
    msgs = chat.build_messages("Four-class estimate: Septoria", hist)
    assert msgs[0]["role"] == "system" and "Four-class estimate: Septoria" in msgs[0]["content"]
    assert "never" in chat.SYSTEM_PROMPT.lower() and len(msgs) == 1 + chat.MAX_HISTORY


def test_stream_reply_uses_groq(monkeypatch):
    seen = {}

    class Delta:  # minimal stand-ins for streamed chunks
        def __init__(self, c): self.content = c

    class Choice:
        def __init__(self, c): self.delta = Delta(c)

    class Chunk:
        def __init__(self, c): self.choices = [Choice(c)]

    class Client:
        def __init__(self, **kw): seen["kw"] = kw; self.chat = self; self.completions = self

        def create(self, **kw):
            seen["create"] = kw
            return iter([Chunk("Hello"), Chunk(None), Chunk(" there")])

    fake = types.SimpleNamespace(Groq=Client, AuthenticationError=type("A", (Exception,), {}),
                                 RateLimitError=type("R", (Exception,), {}), APIConnectionError=type("C", (Exception,), {}),
                                 APIStatusError=type("S", (Exception,), {}))
    monkeypatch.setitem(sys.modules, "groq", fake)
    out = "".join(chat.stream_reply("ctx", [{"role": "user", "content": "hi"}], "k"))
    assert out == "Hello there" and seen["kw"]["api_key"] == "k" and seen["create"]["stream"] is True
    assert seen["create"]["max_completion_tokens"] >= 2000
