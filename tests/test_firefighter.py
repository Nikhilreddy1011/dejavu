"""Tests that firefighter mode's memory ON/OFF switch is real: memory_off must
send the LLM the exact same kind of prompt with no recalled context, and must
never touch Hindsight at all. Both Groq and Hindsight (MemoryService) are mocked."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from app.agents import firefighter
from app.schemas import Diagnosis


@pytest.fixture
def mock_memory_service(monkeypatch):
    mock_instance = MagicMock()
    mock_instance.recall_similar.return_value = [
        {"text": "INC-0401: pool shrink caused ledger-db timeouts", "type": "world", "document_id": "INC-0401"},
    ]
    mock_instance.reflect.return_value = "INC-0401 matches: a DB pool shrink caused this exact symptom."
    mock_cls = MagicMock(return_value=mock_instance)
    monkeypatch.setattr(firefighter, "MemoryService", mock_cls)
    return mock_cls, mock_instance


@pytest.fixture
def mock_chat_json(monkeypatch):
    mock = MagicMock(return_value=Diagnosis(likely_root_cause="db pool exhaustion", confidence=0.8))
    monkeypatch.setattr(firefighter, "chat_json", mock)
    return mock


def test_memory_on_recalls_and_reflects(mock_memory_service, mock_chat_json):
    mock_cls, mock_instance = mock_memory_service

    result = firefighter.diagnose("alert text", ["log line 1"], memory_on=True)

    mock_cls.assert_called_once()
    mock_instance.recall_similar.assert_called_once()
    mock_instance.reflect.assert_called_once()
    assert result.memory_used is True
    assert len(result.evidence) == 1
    assert result.evidence[0].text.startswith("INC-0401")

    # the prompt sent to the LLM must actually contain the recalled evidence
    user_prompt = mock_chat_json.call_args.args[1]
    assert "INC-0401" in user_prompt


def test_memory_off_never_touches_hindsight(mock_memory_service, mock_chat_json):
    mock_cls, mock_instance = mock_memory_service

    result = firefighter.diagnose("alert text", ["log line 1"], memory_on=False)

    mock_cls.assert_not_called()
    mock_instance.recall_similar.assert_not_called()
    mock_instance.reflect.assert_not_called()
    assert result.memory_used is False
    assert result.evidence == []
    assert result.matched_incidents == []
    assert result.estimated_time_saved_minutes == 0

    # the prompt sent to the LLM must NOT contain any recalled/history context
    user_prompt = mock_chat_json.call_args.args[1]
    assert "No memory/history is available" in user_prompt
