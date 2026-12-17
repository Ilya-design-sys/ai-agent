"""Тесты управления историей чата и сценария chat_reply."""

import httpx
import pytest
from src.agent import HabitAgent
from src.chat import SYSTEM_PROMPT, ChatHistory
from src.llm import LlmError, OllamaClient
from src.storage import HabitStorage


def test_build_messages_includes_system_and_history():
    history = ChatHistory(max_pairs=5)
    history.add_exchange("вопрос 1", "ответ 1")
    history.add_exchange("вопрос 2", "ответ 2")

    messages = history.build_messages("вопрос 3")

    assert messages[0] == {"role": "system", "content": SYSTEM_PROMPT}
    assert messages[1] == {"role": "user", "content": "вопрос 1"}
    assert messages[2] == {"role": "assistant", "content": "ответ 1"}
    assert messages[3] == {"role": "user", "content": "вопрос 2"}
    assert messages[4] == {"role": "assistant", "content": "ответ 2"}
    assert messages[-1] == {"role": "user", "content": "вопрос 3"}


def test_clear_removes_history_but_keeps_system():
    history = ChatHistory()
    history.add_exchange("вопрос", "ответ")
    history.clear()

    messages = history.build_messages("новый вопрос")
    assert len(messages) == 2
    assert messages[0]["role"] == "system"
    assert messages[1] == {"role": "user", "content": "новый вопрос"}


def test_max_pairs_trims_oldest():
    history = ChatHistory(max_pairs=2)
    history.add_exchange("в1", "о1")
    history.add_exchange("в2", "о2")
    history.add_exchange("в3", "о3")

    messages = history.build_messages("в4")
    assert len(messages) == 6
    assert messages[1]["content"] == "в2"


def test_history_unchanged_on_llm_error(tmp_path):
    def ok_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"message": {"content": "ок"}})

    def fail_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout", request=request)

    storage = HabitStorage(str(tmp_path / "h.json"))
    llm_ok = OllamaClient(transport=httpx.MockTransport(ok_handler))
    agent = HabitAgent(storage, llm_client=llm_ok)
    agent.chat_reply("привет")

    bad_transport = httpx.MockTransport(fail_handler)
    agent.llm_client = OllamaClient(transport=bad_transport)
    with pytest.raises(LlmError):
        agent.chat_reply("вопрос")

    messages = agent.chat_history.build_messages("новый")
    assert len(messages) == 4
