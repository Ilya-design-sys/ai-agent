"""Клиент Ollama Chat API (/api/chat)."""

import os
from typing import Optional
import httpx

DEFAULT_BASE_URL = "http://localhost:11434"
DEFAULT_MODEL = "qwen2.5:3b"
DEFAULT_TIMEOUT = 120.0


class LlmError(Exception):
    """Ошибка конфигурации или обращения к языковой модели."""


class OllamaClient:
    """Обёртка над POST /api/chat с таймаутом и извлечением текста."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[float] = None,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        env_url = os.getenv("LLM_BASE_URL") or DEFAULT_BASE_URL
        self.base_url = (base_url or env_url).rstrip("/")
        self.model = model or os.getenv("LLM_MODEL") or DEFAULT_MODEL
        if timeout is not None:
            self.timeout = timeout
        else:
            self.timeout = float(os.getenv("LLM_TIMEOUT", DEFAULT_TIMEOUT))
        self.transport = transport

    def chat(self, messages: list[dict]) -> str:
        """Отправляет messages в /api/chat и возвращает текст ответа."""
        if not messages:
            raise LlmError("Список сообщений пуст.")

        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
        }
        try:
            with httpx.Client(
                timeout=self.timeout,
                transport=self.transport,
            ) as client:
                response = client.post(url, json=payload)
        except httpx.TimeoutException as err:
            raise LlmError(
                "Превышено время ожидания " "ответа языковой модели."
            ) from err
        except httpx.RequestError as err:
            msg = f"Сетевая ошибка при обращении к модели: {err}"
            raise LlmError(msg) from err

        if response.status_code != 200:
            raise LlmError(
                f"Модель вернула ошибочный HTTP-статус: " f"{response.status_code}"
            )

        try:
            data = response.json()
        except ValueError as err:
            raise LlmError("Не удалось разобрать JSON-ответ модели.") from err

        if not isinstance(data, dict):
            raise LlmError("Некорректная структура ответа модели.")

        message = data.get("message")
        if not isinstance(message, dict):
            raise LlmError("В ответе модели отсутствует поле message.")

        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise LlmError("Модель вернула пустой текст ответа.")

        return content.strip()
