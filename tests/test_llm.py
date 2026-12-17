"""Тесты клиента Ollama с подменой HTTP-транспорта."""

import json
import httpx
import pytest
from src.llm import LlmError, OllamaClient


def test_chat_success_and_request_payload():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["method"] = request.method
        captured["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={"message": {"role": "assistant", "content": "Привет!"}},
        )

    client = OllamaClient(
        base_url="http://localhost:11434",
        model="qwen2.5:3b",
        transport=httpx.MockTransport(handler),
    )
    reply = client.chat([{"role": "user", "content": "Здравствуй"}])

    assert reply == "Привет!"
    assert captured["method"] == "POST"
    assert captured["url"].endswith("/api/chat")
    assert captured["body"]["model"] == "qwen2.5:3b"
    assert captured["body"]["stream"] is False
    expected_messages = [{"role": "user", "content": "Здравствуй"}]
    assert captured["body"]["messages"] == expected_messages


def test_chat_timeout_raises():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout", request=request)

    client = OllamaClient(transport=httpx.MockTransport(handler))
    with pytest.raises(LlmError, match="время ожидания"):
        client.chat([{"role": "user", "content": "тест"}])


def test_chat_http_error_raises():
    transport = httpx.MockTransport(
        lambda req: httpx.Response(500, text="Internal Server Error")
    )
    client = OllamaClient(transport=transport)
    with pytest.raises(LlmError, match="500"):
        client.chat([{"role": "user", "content": "тест"}])


def test_chat_empty_content_raises():
    empty_payload = {"message": {"role": "assistant", "content": "   "}}
    transport = httpx.MockTransport(lambda req: httpx.Response(200, json=empty_payload))
    client = OllamaClient(transport=transport)
    with pytest.raises(LlmError, match="пустой текст"):
        client.chat([{"role": "user", "content": "тест"}])
