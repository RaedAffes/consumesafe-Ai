#!/usr/bin/env python3
"""AI-assisted pull-request security triage.

Reads Semgrep and Trivy SARIF reports, sends a compact finding summary to a
local Ollama model by default, and writes a Markdown comment for the pull request.
Only standard-library modules are used.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
MESSAGE_LIMIT = 650
MODEL_OUTPUT_LIMIT = 12000
DEFAULT_HOST = "http://127.0.0.1:11434"
DEFAULT_MODEL = "llama3.2:3b"

SYSTEM_PROMPT = """You are a senior DevSecOps engineer performing security triage for a pull request.
You receive findings from a static analysis tool (Semgrep) and a container image scanner (Trivy).

Rules:
- Use only the findings in the message. Do not invent findings, files, package versions, or facts.
- Explain each finding in plain English and separate real risk from likely noise.
- Give concrete remediation steps that a developer can follow.
- Assess false-positive likelihood for each finding as low, medium, or high, with a short reason.
- Keep the whole answer under 500 words.
- If one report is unavailable, mention that gap once.

Organize the answer with technology titles:
### Semgrep (SAST)
Comment on Semgrep findings only. Include risk, concrete remediation, and false-positive likelihood.
### Trivy (image scan)
Comment on Trivy findings only. Include risk, concrete remediation, and false-positive likelihood.
### Next steps
A short checklist of actions before merge."""


@dataclass
class Report:
    label: str
    path: Path
    status: str = "missing"  # loaded, missing, invalid
    total: int = 0
    counts: dict[str, int] = field(default_factory=dict)
    findings: list[dict[str, str]] = field(default_factory=list)
    error: str = ""


def normalize_severity(result: dict[str, Any]) -> str:
    """Normalize SARIF levels and security-severity scores into one scale."""
    properties = result.get("properties") or {}
    raw_score = properties.get("security-severity") or properties.get("severity") or ""
    try:
        score = float(raw_score)
    except (TypeError, ValueError):
        score = None

    if score is not None:
        if score >= 9.0:
            return "critical"
        if score >= 7.0:
            return "high"
        if score >= 4.0:
            return "medium"
        if score > 0:
            return "low"
        return "info"

    level = str(result.get("level") or "").strip().lower()
    if level in SEVERITY_ORDER:
        return level
    return {"error": "high", "warning": "medium", "note": "low", "none": "info"}.get(
        level, "info"
    )


def read_sarif(label: str, path: Path) -> Report:
    """Read one SARIF file and return normalized findings."""
    report = Report(label=label, path=path)
    if not path.is_file():
        report.error = "report file was not found"
        return report

    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        report.status = "invalid"
        report.error = f"report could not be read: {error}"
        return report

    runs = document.get("runs") if isinstance(document, dict) else None
    if not isinstance(runs, list):
        report.status = "invalid"
        report.error = "SARIF file has no 'runs' list"
        return report

    findings: list[dict[str, str]] = []
    for run in runs:
        if not isinstance(run, dict):
            continue
        results = run.get("results") or []
        if not isinstance(results, list):
            continue
        for result in results:
            if not isinstance(result, dict):
                continue

            rule_id = str(result.get("ruleId") or "").strip()
            if not rule_id:
                index = result.get("ruleIndex")
                tool = run.get("tool") or {}
                driver = tool.get("driver") or {}
                rules = driver.get("rules") or []
                if isinstance(index, int) and 0 <= index < len(rules):
                    rule = rules[index] if isinstance(rules[index], dict) else {}
                    rule_id = str(rule.get("id") or "").strip()
            if not rule_id:
                rule_id = "unknown-rule"

            message_block = result.get("message") or {}
            message = " ".join(str(message_block.get("text") or "").split())
            if len(message) > MESSAGE_LIMIT:
                message = message[: MESSAGE_LIMIT - 1].rstrip() + "…"
            if not message:
                message = "(no message supplied by the scanner)"

            location = "location not reported"
            locations = result.get("locations") or []
            if isinstance(locations, list) and locations:
                first = locations[0] if isinstance(locations[0], dict) else {}
                physical = first.get("physicalLocation") or {}
                artifact = physical.get("artifactLocation") or {}
                region = physical.get("region") or {}
                uri = str(artifact.get("uri") or "").strip()
                start_line = region.get("startLine")
                if uri and isinstance(start_line, int):
                    location = f"{uri}:{start_line}"
                elif uri:
                    location = uri

            findings.append(
                {
                    "source": label,
                    "severity": normalize_severity(result),
                    "rule_id": rule_id,
                    "location": location,
                    "message": message,
                }
            )

    findings.sort(key=lambda item: SEVERITY_ORDER.get(item["severity"], 9))
    counts = {severity: 0 for severity in SEVERITY_ORDER}
    for finding in findings:
        counts[finding["severity"]] += 1

    report.status = "loaded"
    report.total = len(findings)
    report.counts = counts
    report.findings = findings
    return report


def normalize_host(raw_host: str) -> str:
    """Return an Ollama API base URL, allowing HTTP only on loopback."""
    host = (raw_host or DEFAULT_HOST).strip().rstrip("/")
    if not host:
        host = DEFAULT_HOST
    if "://" not in host:
        host = f"http://{host}"
    parsed = urllib.parse.urlsplit(host)
    if not parsed.netloc or parsed.scheme not in {"http", "https"}:
        raise ValueError("Ollama host must be an HTTP or HTTPS URL.")
    hostname = (parsed.hostname or "").lower()
    if parsed.scheme == "http" and hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("Ollama hosts outside loopback must use HTTPS.")
    path = parsed.path.rstrip("/")
    if path.endswith("/v1"):
        path = path[:-3]
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, path, "", ""))


def call_ollama(
    host: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    timeout: int,
    api_key: str = "",
) -> str:
    """Call the Ollama chat API, optionally using a bearer token."""

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
        "options": {"temperature": 0.1, "num_ctx": 8192, "num_predict": 1100},
    }
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if api_key.strip():
        headers["Authorization"] = f"Bearer {api_key}"
    request = urllib.request.Request(
        f"{host}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw_body = response.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")[:500]
        if error.code == 404:
            raise RuntimeError(
                f"Ollama returned HTTP 404. Check that model '{model}' is available. "
                f"Details: {body}"
            ) from error
        raise RuntimeError(f"Ollama returned HTTP {error.code}: {body}") from error
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        reason = getattr(error, "reason", error)
        raise RuntimeError(f"Could not call Ollama at {host}: {reason}") from error

    try:
        data = json.loads(raw_body)
    except json.JSONDecodeError as error:
        raise RuntimeError("Ollama returned a non-JSON response.") from error

    content = ""
    message = data.get("message") if isinstance(data, dict) else None
    if isinstance(message, dict):
        content = str(message.get("content") or "")
    if not content:
        raise RuntimeError("Ollama returned an empty response.")
    return content.strip()


def clean_inline(value: str, limit: int = 180) -> str:
    text = " ".join(str(value or "").split())
    return text[: limit - 1].rstrip() + "…" if len(text) > limit else text


def status_for(report: Report) -> str:
    if report.status == "loaded":
        return "available"
    if report.status == "invalid":
        return "could not be read"
    return "not provided"


def report_table_row(report: Report, label: str) -> str:
    if report.status == "loaded":
        counts = report.counts
        return (
            f"| {label} | {status_for(report)} | {report.total} | {counts.get('critical', 0)} | "
            f"{counts.get('high', 0)} | {counts.get('medium', 0)} | "
            f"{counts.get('low', 0) + counts.get('info', 0)} |"
        )
    return f"| {label} | {status_for(report)} | - | - | - | - | - |"


def build_comment(
    *,
    reports: list[Report],
    report_labels: dict[str, str],
    provider: str,
    model: str,
    host: str,
    repository: str,
    pr_title: str,
    pr_url: str,
    selected: list[dict[str, str]],
    total_findings: int,
    max_findings: int,
    ai_text: str,
    ai_error: str,
) -> str:
    lines: list[str] = ["<!-- consumesafe-ai-triage -->", "## AI security triage", ""]

    if pr_title:
        title = clean_inline(pr_title, 140)
        pr_line = f"**Pull request:** [{title}]({pr_url})" if pr_url else f"**Pull request:** {title}"
        if repository:
            pr_line += f" in `{repository}`"
        lines.extend([pr_line, ""])
    elif repository:
        lines.extend([f"**Repository:** `{repository}`", ""])

    lines.append(
        f"**Model:** `{clean_inline(model, 60)}` through {provider} "
        f"at `{clean_inline(host, 120)}`."
    )
    lines.extend(
        [
            "",
            "> AI-generated advice can be wrong. A human must review every finding before merge or dismissal.",
            "",
            "### Scan summary",
            "",
            "| Scan | Status | Findings | Critical | High | Medium | Low / Info |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for report in reports:
        lines.append(report_table_row(report, report_labels[report.label]))

    not_available = [
        f"{report_labels[report.label]} ({report.error})"
        for report in reports
        if report.status != "loaded"
    ]
    if not_available:
        lines.extend(["", "Unavailable reports: " + "; ".join(not_available) + "."])

    if total_findings > len(selected):
        lines.extend(
            [
                "",
                f"Only the {len(selected)} highest-priority findings of {total_findings} "
                "were sent to the model. Full details are in the workflow artifacts.",
            ]
        )

    lines.extend(["", "### Findings by tool", ""])

    tool_sections = {
        "semgrep": "Semgrep (SAST)",
        "trivy": "Trivy (image scan)",
    }

    ai_sections: dict[str, str] = {}
    if ai_text:
        for source, heading in tool_sections.items():
            escaped_heading = heading.replace("(", r"\(").replace(")", r"\)")
            match = re.search(
                rf"^###\s*{escaped_heading}\s*$"
                rf"(.*?)(?=^###\s|\Z)",
                ai_text,
                flags=re.MULTILINE | re.DOTALL,
            )
            ai_sections[source] = match.group(1).strip() if match else ""

    for report in reports:
        label = report_labels[report.label]
        lines.extend([f"## {label}", ""])

        if report.status != "loaded":
            lines.extend(
                [
                    f"**Status:** unavailable",
                    "",
                    f"- Reason: {clean_inline(report.error or 'report not provided', 300)}",
                    "",
                    "**Findings:** not available",
                    "",
                ]
            )
        else:
            counts = report.counts
            lines.extend(
                [
                    f"**Status:** available",
                    "",
                    f"| Findings | Critical | High | Medium | Low / Info |",
                    f"| ---: | ---: | ---: | ---: | ---: |",
                    f"| {report.total} | {counts.get('critical', 0)} | "
                    f"{counts.get('high', 0)} | {counts.get('medium', 0)} | "
                    f"{counts.get('low', 0) + counts.get('info', 0)} |",
                    "",
                ]
            )

            report_findings = [
                finding
                for finding in selected
                if finding["source"] == report.label
            ]
            if not report_findings:
                lines.extend(["**Result:** No findings were reported.", ""])
            else:
                lines.append("**Findings:**")
                lines.append("")
                for finding in report_findings:
                    finding_number = selected.index(finding) + 1
                    lines.extend(
                        [
                            f"- **#{finding_number} `{clean_inline(finding['rule_id'], 100)}`**",
                            f"  - Severity: **{finding['severity'].title()}**",
                            f"  - Location: `{clean_inline(finding['location'], 180)}`",
                            f"  - Message: {clean_inline(finding['message'], 650)}",
                        ]
                    )
                lines.append("")

        ai_section = ai_sections.get(report.label)
        if ai_error:
            lines.extend(
                [
                    "**AI assessment:** unavailable",
                    "",
                    f"- Reason: {clean_inline(ai_error, 500)}",
                    "",
                ]
            )
        elif ai_section:
            lines.extend(["**AI assessment:**", "", ai_section, ""])
        elif report.status == "loaded":
            lines.extend(
                [
                    "**AI assessment:**",
                    "",
                    "- No AI triage was needed because this tool reported no findings.",
                    "",
                ]
            )

    lines.extend(
        [
            "",
            "---",
            "<sub>Generated by `scripts/ai_pr_triage.py`. Only scanner metadata and messages were sent "
            "to the configured Ollama service; no source code was sent. A missing finding is not proof "
            "of safety.</sub>",
            "",
        ]
    )
    return "\n".join(lines)


def build_prompt(
    *,
    reports: list[Report],
    selected: list[dict[str, str]],
    total_findings: int,
    repository: str,
    pr_title: str,
) -> str:
    lines = [
        "Triage these pull-request security findings.",
        f"Repository: {repository or 'unknown'}",
    ]
    if pr_title:
        lines.append(f"Pull request: {clean_inline(pr_title, 180)}")

    lines.append("")
    lines.append("Scanner summary:")
    for report in reports:
        if report.status == "loaded":
            counts = ", ".join(
                f"{severity} {count}" for severity, count in report.counts.items() if count
            )
            lines.append(
                f"- {report.label}: {report.total} finding(s)"
                + (f" ({counts})" if counts else "")
            )
        else:
            lines.append(f"- {report.label}: NOT AVAILABLE ({report.error})")

    lines.append("")
    if total_findings > len(selected):
        lines.append(
            f"Showing the top {len(selected)} of {total_findings} findings. "
            "Do not assume the omitted findings are harmless."
        )
    lines.append(f"Findings ({len(selected)}):")
    if not selected:
        lines.append("- None.")
    for index, finding in enumerate(selected, start=1):
        lines.append(
            f"{index}. [{finding['source']} | {finding['severity']} | {finding['rule_id']}] "
            f"{finding['location']} — {finding['message']}"
        )
    lines.append("")
    lines.append("Write the triage in plain English and follow the required Markdown headings.")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Send Semgrep and Trivy SARIF findings to Ollama and write a PR comment."
    )
    parser.add_argument("--semgrep", default="reports/semgrep.sarif", help="Semgrep SARIF path")
    parser.add_argument("--trivy", default="reports/trivy.sarif", help="Trivy SARIF path")
    parser.add_argument("--output", default="triage-comment.md", help="Markdown comment path")
    parser.add_argument(
        "--host",
        default=os.environ.get("OLLAMA_HOST", DEFAULT_HOST),
        help="Ollama API host (env: OLLAMA_HOST)",
    )
    parser.add_argument(
        "--model",
        default=os.environ.get("OLLAMA_MODEL", DEFAULT_MODEL),
        help="Ollama model name (env: OLLAMA_MODEL)",
    )
    parser.add_argument("--timeout", type=int, default=300, help="Ollama request timeout in seconds")
    parser.add_argument(
        "--max-findings", type=int, default=20, help="Maximum findings sent to the model"
    )
    parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--pr-title", default="")
    parser.add_argument("--pr-url", default="")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    labels = {"semgrep": "Semgrep (SAST)", "trivy": "Trivy (image scan)"}

    reports = [
        read_sarif("semgrep", Path(args.semgrep)),
        read_sarif("trivy", Path(args.trivy)),
    ]

    merged: list[dict[str, str]] = []
    for report in reports:
        merged.extend(report.findings)
    merged.sort(key=lambda item: SEVERITY_ORDER.get(item["severity"], 9))
    total_findings = len(merged)
    selected = merged[: max(args.max_findings, 1)]

    errors = [f"{labels[r.label]}: {r.error}" for r in reports if r.status == "invalid"]
    ai_text = ""
    ai_error = ""
    exit_code = 1 if errors else 0
    api_key = os.environ.get("OLLAMA_API_KEY", "")
    provider = "Ollama"

    try:
        host = normalize_host(args.host)
    except ValueError as error:
        host = args.host
        ai_error = str(error)

    if not ai_error and selected:
        try:
            prompt = build_prompt(
                reports=reports,
                selected=selected,
                total_findings=total_findings,
                repository=args.repository,
                pr_title=args.pr_title,
            )
            ai_text = call_ollama(
                host, args.model, SYSTEM_PROMPT, prompt, args.timeout, api_key
            )
        except (RuntimeError, ValueError) as error:
            ai_error = str(error)
            exit_code = 1

    comment = build_comment(
        reports=reports,
        report_labels=labels,
        provider=provider,
        model=args.model,
        host=host,
        repository=args.repository,
        pr_title=args.pr_title,
        pr_url=args.pr_url,
        selected=selected,
        total_findings=total_findings,
        max_findings=args.max_findings,
        ai_text=ai_text,
        ai_error=ai_error or ("; ".join(errors) if errors else ""),
    )

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(comment, encoding="utf-8")

    print(
        f"Wrote {output_path} "
        f"(semgrep={reports[0].status}/{reports[0].total}, "
        f"trivy={reports[1].status}/{reports[1].total}, ai={'ok' if ai_text else 'not run'})"
    )
    if ai_error:
        print(f"AI triage error: {ai_error}", file=sys.stderr)
    if errors:
        print("Report errors: " + "; ".join(errors), file=sys.stderr)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
