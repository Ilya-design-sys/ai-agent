"""Управление историей диалога с языковой моделью."""

from typing import List

SYSTEM_PROMPT = (
    "Ты — помощник по формированию полезных привычек. "
    "Отвечай кратко, по делу, на русском языке. "
    "Давай практичные советы: как начать привычку, как не бросить, "
    "как отслеживать прогресс. Не выдумывай факты о пользователе."
)

MAX_PAIRS = 10


class ChatHistory:
    """Хранит системный промпт и пары сообщений user/assistant."""

    def __init__(self, max_pairs: int = MAX_PAIRS) -> None:
        self.max_pairs = max_pairs
        self._pairs: List[dict] = []

    def clear(self) -> None:
        self._pairs.clear()

    def build_messages(self, current_user_text: str) -> List[dict]:
        """Формирует полный список сообщений для запроса."""
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(self._pairs)
        messages.append({"role": "user", "content": current_user_text})
        return messages

    def add_exchange(self, user_text: str, assistant_text: str) -> None:
        """Добавляет пару после успешного ответа."""
        self._pairs.append({"role": "user", "content": user_text})
        self._pairs.append({"role": "assistant", "content": assistant_text})
        while len(self._pairs) > self.max_pairs * 2:
            self._pairs.pop(0)
            self._pairs.pop(0)

    def pair_count(self) -> int:
        return len(self._pairs) // 2
