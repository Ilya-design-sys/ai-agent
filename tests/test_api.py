"""Автоматические тесты сетевого клиента с подменой транспорта."""

import httpx
import pytest
from src.agent import HabitAgent
from src.api import ApiError, BookApiClient
from src.storage import HabitStorage


def test_search_book_success_and_request_params(tmp_path):
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["url"] = str(request.url)
        captured["q"] = request.url.params.get("q")
        captured["limit"] = request.url.params.get("limit")
        return httpx.Response(
            200,
            json={
                "docs": [
                    {
                        "title": "Atomic Habits",
                        "author_name": ["James Clear"],
                        "first_publish_year": 2018,
                    }
                ]
            },
        )

    transport = httpx.MockTransport(handler)
    client = BookApiClient(transport=transport)
    agent = HabitAgent(HabitStorage(str(tmp_path / "h.json")), client)

    result = agent.find_book("Atomic Habits")

    assert captured["method"] == "GET"
    assert captured["url"].startswith("https://openlibrary.org/search.json")
    assert captured["q"] == "Atomic Habits"
    assert captured["limit"] == "1"
    assert result == {
        "found": True,
        "title": "Atomic Habits",
        "author": "James Clear",
        "year": 2018,
    }


def test_search_book_not_found():
    resp = httpx.Response(200, json={"docs": []})
    transport = httpx.MockTransport(lambda req: resp)
    client = BookApiClient(transport=transport)
    assert client.search_book("abracadabra") == {"found": False}


def test_search_book_empty_query():
    client = BookApiClient()
    with pytest.raises(ValueError):
        client.search_book("   ")


def test_search_book_timeout():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout", request=request)

    client = BookApiClient(transport=httpx.MockTransport(handler))
    with pytest.raises(ApiError, match="время ожидания"):
        client.search_book("Python")


def test_search_book_network_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no connection", request=request)

    client = BookApiClient(transport=httpx.MockTransport(handler))
    with pytest.raises(ApiError, match="Сетевая ошибка"):
        client.search_book("Python")


def test_search_book_http_error_status():
    transport = httpx.MockTransport(
        lambda req: httpx.Response(503, text="Service Unavailable")
    )
    client = BookApiClient(transport=transport)
    with pytest.raises(ApiError, match="503"):
        client.search_book("Python")


def test_search_book_invalid_json():
    resp = httpx.Response(200, text="not-a-json")
    transport = httpx.MockTransport(lambda req: resp)
    client = BookApiClient(transport=transport)
    with pytest.raises(ApiError, match="JSON"):
        client.search_book("Python")


def test_search_book_missing_required_fields():
    transport = httpx.MockTransport(
        lambda req: httpx.Response(200, json={"unexpected": 123})
    )
    client = BookApiClient(transport=transport)
    with pytest.raises(ApiError, match="обязательные данные"):
        client.search_book("Python")
