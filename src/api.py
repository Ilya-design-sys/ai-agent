"""Модуль сетевого взаимодействия с внешним HTTPS API (Open Library)."""

from typing import Optional
import httpx

OPEN_LIBRARY_URL = "https://openlibrary.org/search.json"


class ApiError(Exception):
    """Ошибка при обращении к внешнему API или разборе ответа."""


class BookApiClient:
    """Клиент для поиска книг через Open Library API."""

    def __init__(
        self,
        timeout: float = 5.0,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self.timeout = timeout
        self.transport = transport

    def search_book(self, query: str) -> dict:
        clean_query = query.strip()
        if not clean_query:
            raise ValueError("Поисковый запрос не может быть пустым.")

        params = {"q": clean_query, "limit": 1}
        try:
            with httpx.Client(
                timeout=self.timeout,
                verify=True,
                transport=self.transport,
            ) as client:
                response = client.get(OPEN_LIBRARY_URL, params=params)
        except httpx.TimeoutException as err:
            raise ApiError("Превышено время ожидания ответа сервера.") from err
        except httpx.RequestError as err:
            raise ApiError(f"Сетевая ошибка при запросе: {err}") from err

        if response.status_code != 200:
            raise ApiError(
                f"Сервер вернул ошибочный HTTP-статус: {response.status_code}"
            )

        try:
            payload = response.json()
        except ValueError as err:
            raise ApiError("Не удалось разобрать JSON-ответ сервера.") from err

        if not isinstance(payload, dict):
            raise ApiError("В ответе отсутствуют обязательные данные.")
        docs = payload.get("docs")
        if not isinstance(docs, list):
            raise ApiError("В ответе сервера отсутствуют обязательные данные.")

        if not docs:
            return {"found": False}

        first = docs[0]
        title = first.get("title")
        if not isinstance(title, str) or not title.strip():
            raise ApiError("В ответе сервера отсутствует название книги.")

        authors = first.get("author_name")
        author = "Неизвестен"
        if isinstance(authors, list) and authors:
            author = authors[0]
        year = first.get("first_publish_year", "неизвестен")

        return {
            "found": True,
            "title": title,
            "author": author,
            "year": year,
        }
