from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from app.llm.client import FakeLLMClient, LLMError, OllamaClient


class FakeResponse:
    def __init__(
        self,
        payload: dict[str, Any],
        status_code: int = 200,
    ) -> None:
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            request = httpx.Request("POST", "http://ollama:11434/api/chat")
            response = httpx.Response(self.status_code, request=request)
            raise httpx.HTTPStatusError(
                f"HTTP {self.status_code}",
                request=request,
                response=response,
            )

    def json(self) -> dict[str, Any]:
        return self._payload


def test_sends_schema_and_returns_content(monkeypatch):
    sent: dict[str, Any] = {}

    def fake_post(url: str, json: dict[str, Any], timeout: float) -> FakeResponse:
        sent.update(url=url, body=json, timeout=timeout)
        return FakeResponse({"message": {"content": '{"questions": []}'}})

    monkeypatch.setattr(httpx, "post", fake_post)
    client = OllamaClient("http://ollama:11434/", "qwen2.5:3b", timeout=5)
    out = client.generate_json("sys", "prompt", {"type": "object"})

    assert out == '{"questions": []}'
    assert sent["url"] == "http://ollama:11434/api/chat"
    assert sent["body"]["model"] == "qwen2.5:3b"
    assert sent["body"]["format"] == {"type": "object"}
    assert sent["body"]["stream"] is False
    assert sent["body"]["options"] == {"temperature": 0.2}
    assert sent["timeout"] == 5


def test_timeout_becomes_llm_error(monkeypatch):
    def slow_post(*args: Any, **kwargs: Any) -> FakeResponse:
        raise httpx.ReadTimeout("too slow")

    monkeypatch.setattr(httpx, "post", slow_post)
    with pytest.raises(LLMError, match="уақыты"):
        OllamaClient("http://ollama", "m", timeout=1).generate_json("s", "p", {})


def test_http_500_becomes_llm_error(monkeypatch):
    def error_post(*args: Any, **kwargs: Any) -> FakeResponse:
        return FakeResponse({"error": "internal"}, status_code=500)

    monkeypatch.setattr(httpx, "post", error_post)
    with pytest.raises(LLMError):
        OllamaClient("http://ollama", "m", timeout=5).generate_json("s", "p", {})


def test_status_reports_up_model_missing_and_down(monkeypatch):
    client = OllamaClient("http://ollama:11434", "qwen2.5:3b", timeout=5)

    monkeypatch.setattr(
        httpx,
        "get",
        lambda *a, **kw: FakeResponse({"models": [{"name": "qwen2.5:3b"}]}),
    )
    assert client.status() == "up"

    monkeypatch.setattr(
        httpx,
        "get",
        lambda *a, **kw: FakeResponse({"models": [{"name": "llama3:latest"}]}),
    )
    assert client.status() == "model-missing"

    def down_get(*args: Any, **kwargs: Any) -> FakeResponse:
        raise httpx.ConnectError("Connection refused")

    monkeypatch.setattr(httpx, "get", down_get)
    assert client.status() == "down"


def test_fake_llm_client_returns_json_and_fake_status():
    client = FakeLLMClient()
    assert client.status() == "fake"
    data = json.loads(client.generate_json("sys", "prompt", {"type": "object"}))
    assert "questions" in data
    assert len(data["questions"]) >= 1
