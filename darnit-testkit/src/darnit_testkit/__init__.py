"""Framework-neutral testing toolkit for Darnit plugin authors."""

from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable

from darnit.core.models import CheckResult, CheckStatus
from darnit.core.plugin import ComplianceImplementation


@dataclass
class CheckTestCase:
    """A single author-facing test case for a compliance check."""

    case_id: str
    control_id: str
    expected_status: CheckStatus
    require_evidence: bool = True
    expected_source: str | None = None
    rationale: str = ""


@dataclass
class CaseReportEntry:
    """Normalized outcome for one CheckTestCase."""

    case_id: str
    control_id: str
    expected_status: str
    actual_status: str
    passed: bool
    evidence_summary: str
    failure_reason: str | None = None


def create_temp_repo(
    files: dict[str, str],
    prefix: str = "darnit test repo ",
) -> Path:
    """Create a temporary repository directory (supports spaces in path)."""
    root = Path(tempfile.mkdtemp(prefix=prefix))
    for rel_path, content in files.items():
        target = root / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return root


def cleanup_temp_repo(path: Path) -> None:
    """Remove a temporary repository directory."""
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)


def assert_check_result(
    result: CheckResult,
    case: CheckTestCase,
) -> CaseReportEntry:
    """Validate a CheckResult against a CheckTestCase without swallowing missing evidence."""
    if not isinstance(result, CheckResult):
        raise AssertionError(
            f"[{case.case_id}] Expected CheckResult, got {type(result).__name__}"
        )

    failures: list[str] = []
    if result.status != case.expected_status:
        failures.append(
            f"status mismatch: expected {case.expected_status.value}, got {result.status.value}"
        )

    if case.require_evidence:
        if result.evidence is None or not str(result.evidence).strip():
            failures.append("missing or empty evidence")

    if case.expected_source is not None and result.source != case.expected_source:
        failures.append(
            f"source mismatch: expected {case.expected_source!r}, got {result.source!r}"
        )

    evidence_summary = (
        str(result.evidence).strip()[:120]
        if result.evidence and str(result.evidence).strip()
        else "<none>"
    )
    entry = CaseReportEntry(
        case_id=case.case_id,
        control_id=case.control_id,
        expected_status=case.expected_status.value,
        actual_status=result.status.value,
        passed=len(failures) == 0,
        evidence_summary=evidence_summary,
        failure_reason="; ".join(failures) if failures else None,
    )
    if failures:
        raise AssertionError(
            f"[{case.case_id}] Control {case.control_id} failed: {entry.failure_reason}"
        )
    return entry


def assert_is_compliance_plugin(impl: Any) -> None:
    """Verify an object satisfies Darnit's ComplianceImplementation protocol."""
    if not isinstance(impl, ComplianceImplementation):
        raise AssertionError(
            f"{type(impl).__name__} does not implement ComplianceImplementation"
        )


def write_report(
    entries: list[CaseReportEntry],
    output_path: Path,
    pinned_darnit_ref: str,
    note: str = "Contract demonstration only; not a statistical reliability estimate.",
) -> dict[str, Any]:
    """Write a concise JSON report of testkit case results."""
    payload = {
        "pinned_darnit_ref": pinned_darnit_ref,
        "note": note,
        "total_cases": len(entries),
        "passed_cases": sum(1 for e in entries if e.passed),
        "cases": [asdict(e) for e in entries],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


__all__ = [
    "CaseReportEntry",
    "CheckTestCase",
    "assert_check_result",
    "assert_is_compliance_plugin",
    "cleanup_temp_repo",
    "create_temp_repo",
    "write_report",
]
