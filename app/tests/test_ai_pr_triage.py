"""Tests for local Ollama requests used by PR triage."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.ai_pr_triage import call_ollama, normalize_host, parse_args  # noqa: E402


class FakeResponse:
    def __init__(self, body: dict):
        self.body = json.dumps(body).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def read(self):
        return self.body


def test_call_ollama_uses_chat_api_without_requiring_auth():
    response = FakeResponse({"message": {"content": "Triage result"}})
    with patch("scripts.ai_pr_triage.urllib.request.urlopen", return_value=response) as urlopen:
        result = call_ollama(
            "http://127.0.0.1:11434",
            "llama3.2:3b",
            "system",
            "findings",
            30,
        )

    request = urlopen.call_args.args[0]
    assert request.full_url == "http://127.0.0.1:11434/api/chat"
    assert request.get_header("Authorization") is None
    assert json.loads(request.data)["model"] == "llama3.2:3b"
    assert result == "Triage result"


def test_call_ollama_uses_bearer_auth_when_configured():
    response = FakeResponse({"message": {"content": "Triage result"}})
    with patch("scripts.ai_pr_triage.urllib.request.urlopen", return_value=response) as urlopen:
        call_ollama(
            "https://ollama.example",
            "model",
            "system",
            "findings",
            30,
            api_key="test-api-key",
        )

    assert urlopen.call_args.args[0].get_header("Authorization") == "Bearer test-api-key"


@pytest.mark.parametrize("host", ["http://example.com", "http://192.168.1.10"])
def test_normalize_host_rejects_non_loopback_plain_http(host):
    with pytest.raises(ValueError, match="must use HTTPS"):
        normalize_host(host)


def test_normalize_host_allows_local_ollama_http():
    assert normalize_host("http://localhost:11434/v1") == "http://localhost:11434"


def test_triage_defaults_to_local_ollama():
    args = parse_args([])

    assert args.host == "http://127.0.0.1:11434"
    assert args.model == "llama3.2:3b"
