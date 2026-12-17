"""Модуль логики обработки операций над привычками."""

from datetime import date
from typing import List, Optional
from src.api import BookApiClient
from src.storage import HabitStorage


class HabitAgent:
    """Бизнес-логика агента по управлению привычками."""

    def __init__(
        self,
        storage: HabitStorage,
        api_client: Optional[BookApiClient] = None,
    ) -> None:
        self.storage = storage
        self.api_client = api_client or BookApiClient()

    def create_habit(self, name: str, target_days: int) -> dict:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Название не может быть пустым.")
        if target_days <= 0:
            raise ValueError("Цель в днях должна быть > 0.")
        return self.storage.add_habit(clean_name, target_days)

    def list_habits(self) -> List[dict]:
        return self.storage.get_all()

    def complete_habit(
        self, habit_id: int, completion_date: Optional[date] = None
    ) -> dict:
        if habit_id <= 0:
            raise ValueError("ID должен быть больше 0.")
        return self.storage.mark_completed(habit_id, completion_date)

    def find_book(self, query: str) -> dict:
        return self.api_client.search_book(query)
