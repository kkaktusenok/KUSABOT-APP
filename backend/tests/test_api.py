import json

import httpx
import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DATA_DIR", tmp_path / "data")
    main.DATA_DIR.mkdir()
    return TestClient(main.app)


@pytest.fixture
def ollama(monkeypatch):
    """Replace Ollama with a fake handler; requests are recorded."""

    def install(handler):
        requests = []

        def record(request):
            requests.append(request)
            return handler(request)

        monkeypatch.setattr(
            main,
            "ollama_client",
            lambda: httpx.AsyncClient(
                base_url="http://ollama", transport=httpx.MockTransport(record)
            ),
        )
        return requests

    return install


def ndjson(*items):
    return "\n".join(json.dumps(i) for i in items)


def events(response):
    return [json.loads(line) for line in response.text.splitlines()]


def ask(api, *messages, **extra):
    return api.post("/generate", json={"messages": list(messages), **extra})


USER = {"role": "user", "content": "Hi"}


# --- generate ---


def test_generate_streams_tokens(api, ollama):
    reply = ndjson(
        {"message": {"content": "Hel"}, "done": False},
        {"message": {"content": "lo"}, "done": False},
        {"message": {"content": ""}, "done": True},
    )
    ollama(lambda r: httpx.Response(200, text=reply))
    assert events(ask(api, USER)) == [{"token": "Hel"}, {"token": "lo"}, {"done": True}]


def test_generate_sends_whole_conversation(api, ollama):
    requests = ollama(lambda r: httpx.Response(200, text=ndjson({"done": True})))
    history = [
        {"role": "user", "content": "My name is Dan"},
        {"role": "assistant", "content": "Hi Dan"},
        {"role": "user", "content": "What is my name?"},
    ]
    ask(api, *history, model="qwen3:8b")
    sent = json.loads(requests[0].content)
    assert sent["messages"] == history
    assert sent["model"] == "qwen3:8b"


def test_generate_limits_history(api, ollama, monkeypatch):
    monkeypatch.setattr(main, "MAX_HISTORY", 3)
    requests = ollama(lambda r: httpx.Response(200, text=ndjson({"done": True})))
    ask(api, *({"role": "user", "content": str(i)} for i in range(10)))
    sent = json.loads(requests[0].content)
    assert [m["content"] for m in sent["messages"]] == ["7", "8", "9"]


def test_generate_reports_ollama_error(api, ollama):
    ollama(lambda r: httpx.Response(404, text="model not found"))
    assert "model not found" in events(ask(api, USER))[0]["error"]


def test_generate_reports_ollama_down(api, ollama):
    def down(request):
        raise httpx.ConnectError("refused")

    ollama(down)
    assert "Ollama unavailable" in events(ask(api, USER))[0]["error"]


def test_generate_reports_truncated_stream(api, ollama):
    ollama(lambda r: httpx.Response(200, text=ndjson({"message": {"content": "Hel"}})))
    assert "error" in events(ask(api, USER))[-1]


def test_generate_rejects_empty_conversation(api):
    assert ask(api).status_code == 422


# --- models ---


def test_models_lists_default_first(api, ollama):
    tags = {"models": [{"name": "a:1b"}, {"name": main.DEFAULT_MODEL}]}
    ollama(lambda r: httpx.Response(200, json=tags))
    assert api.get("/models").json() == [main.DEFAULT_MODEL, "a:1b"]


def test_models_returns_503_when_ollama_down(api, ollama):
    ollama(lambda r: httpx.Response(500))
    assert api.get("/models").status_code == 503


# --- chats ---

CHAT = {"id": "1766000000000", "title": "Hi", "messages": [{"role": "user", "text": "Hi"}]}


def test_chat_save_list_delete(api):
    assert api.post("/save_chat", json=CHAT).status_code == 200
    assert [c["id"] for c in api.get("/get_chats").json()] == [CHAT["id"]]
    assert api.delete(f"/delete_chat/{CHAT['id']}").status_code == 200
    assert api.get("/get_chats").json() == []
    assert api.delete(f"/delete_chat/{CHAT['id']}").status_code == 404


@pytest.mark.parametrize("bad_id", ["../evil", "/tmp/evil", "a/b", "..", "", "x\n"])
def test_save_chat_rejects_unsafe_ids(api, tmp_path, bad_id):
    assert api.post("/save_chat", json={**CHAT, "id": bad_id}).status_code == 422
    assert not list(tmp_path.rglob("*.json"))


def test_get_chats_skips_broken_files(api):
    (main.DATA_DIR / "broken.json").write_text("{not json")
    api.post("/save_chat", json=CHAT)
    assert len(api.get("/get_chats").json()) == 1
