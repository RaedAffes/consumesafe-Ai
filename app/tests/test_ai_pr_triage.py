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

from scripts.ai_pr_triage import (  # noqa: E402
    Report,
    build_comment,
    call_ollama,
    normalize_host,
    parse_args,
)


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


def test_build_comment_groups_findings_under_technology_titles():
    semgrep = Report(
        label="semgrep",
        path=Path("semgrep.sarif"),
        status="loaded",
        total=1,
        counts={"critical": 0, "high": 1, "medium": 0, "low": 0, "info": 0},
        findings=[
            {
                "source": "semgrep",
                "severity": "high",
                "rule_id": "python.lang.security.audit.eval",
                "location": "app/example.py:10",
                "message": "Avoid evaluating attacker-controlled input.",
            }
        ],
    )
    trivy = Report(
        label="trivy",
        path=Path("trivy.sarif"),
        status="loaded",
        total=0,
        counts={"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0},
    )
    finding = semgrep.findings[0]

    comment = build_comment(
        reports=[semgrep, trivy],
        report_labels={
            "semgrep": "Semgrep (SAST)",
            "trivy": "Trivy (image scan)",
        },
        provider="Ollama",
        model="llama3.2:3b",
        host="http://127.0.0.1:11434",
        repository="RaedAffes/consumesafe-Ai",
        pr_title="Test PR",
        pr_url="https://example.test/pr/2",
        selected=[finding],
        total_findings=1,
        max_findings=20,
        ai_text="### Semgrep (SAST)\nReview the eval call.",
        ai_error="",
    )

    assert "### Findings by tool" in comment
    assert "## Semgrep (SAST)" in comment
    assert "## Trivy (image scan)" in comment
    assert "python.lang.security.audit.eval" in comment
    assert "**Result:** No findings were reported." in comment
    assert "| 0 | 0 | 0 | 0 | 0 |" in comment
