"""Tests for local and cloud Ollama API requests used by PR triage."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import patch

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.ai_pr_triage import call_ollama  # noqa: E402


class FakeResponse:
    def __init__(self, body: dict):
        self.body = json.dumps(body).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def read(self):
        return self.body


def test_call_ollama_cloud_uses_bearer_auth_and_chat_api():
    response = FakeResponse({"message": {"content": "Triage result"}})
    with patch("scripts.ai_pr_triage.urllib.request.urlopen", return_value=response) as urlopen:
        result = call_ollama(
            "https://ollama.com",
            "gpt-oss:20b-cloud",
            "system",
            "findings",
            30,
            api_key="test-api-key",
        )

    request = urlopen.call_args.args[0]
    assert request.full_url == "https://ollama.com/api/chat"
    assert request.get_header("Authorization") == "Bearer test-api-key"
    assert json.loads(request.data)["model"] == "gpt-oss:20b-cloud"
    assert result == "Triage result"


def test_call_ollama_local_does_not_add_auth_header():
    response = FakeResponse({"message": {"content": "Local result"}})
    with patch("scripts.ai_pr_triage.urllib.request.urlopen", return_value=response) as urlopen:
        result = call_ollama(
            "http://localhost:11434",
            "llama3.2",
            "system",
            "findings",
            30,
        )

    request = urlopen.call_args.args[0]
    assert request.full_url == "http://localhost:11434/api/chat"
    assert request.get_header("Authorization") is None
    assert result == "Local result"
