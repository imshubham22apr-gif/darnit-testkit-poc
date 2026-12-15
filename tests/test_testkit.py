"""Offline, deterministic test suite for darnit-testkit and darnit-example-plugin."""

from __future__ import annotations

import ast
import json
import socket
from pathlib import Path

import pytest
from darnit.core.discovery import clear_cache, discover_implementations
from darnit.core.models import CheckResult, CheckStatus
from darnit_testchecks.implementation import CustomStepsImplementation

from darnit_example_plugin import ExampleSecurityImplementation
from darnit_testkit import (
    CaseReportEntry,
    CheckTestCase,
    assert_check_result,
    assert_is_compliance_plugin,
    cleanup_temp_repo,
    create_temp_repo,
    write_report,
)

POC_ROOT = Path(__file__).resolve().parent.parent
FIXTURES_DIR = POC_ROOT / "examples" / "fixtures"
PINNED_REF = "322628525840b6b1940f1aaf731812ff1e459493"


@pytest.fixture(autouse=True)
def _block_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure all default tests run completely offline."""

    def _no_network(*args, **kwargs):
        raise RuntimeError("Network access is disabled in offline testkit suite")

    monkeypatch.setattr(socket, "socket", _no_network)


def test_temp_repo_with_spaces_and_cleanup() -> None:
    repo = create_temp_repo({"SECURITY.md": "Report to sec@example.org"}, prefix="darnit space test ")
    try:
        assert " " in repo.name
        assert (repo / "SECURITY.md").is_file()
    finally:
        cleanup_temp_repo(repo)
    assert not repo.exists()


def test_independent_plugin_discovery_and_protocol() -> None:
    clear_cache()
    impls = discover_implementations()
    assert "example-sec" in impls
    assert_is_compliance_plugin(impls["example-sec"])


def test_upstream_testchecks_protocol_compatibility() -> None:
    upstream_impl = CustomStepsImplementation()
    assert_is_compliance_plugin(upstream_impl)
    assert upstream_impl.get_framework_config_path().is_file()


def test_example_plugin_cases_and_emit_report() -> None:
    impl = ExampleSecurityImplementation()
    entries: list[CaseReportEntry] = []

    cases = [
        (
            FIXTURES_DIR / "pass",
            CheckTestCase(
                case_id="ex-pass",
                control_id="EX-SEC-01",
                expected_status=CheckStatus.PASS,
                expected_source="example-sec",
                rationale="SECURITY.md exists with contact.",
            ),
        ),
        (
            FIXTURES_DIR / "fail",
            CheckTestCase(
                case_id="ex-fail",
                control_id="EX-SEC-01",
                expected_status=CheckStatus.FAIL,
                expected_source="example-sec",
                rationale="SECURITY.md lacks a reporting contact.",
            ),
        ),
        (
            FIXTURES_DIR / "unknown",
            CheckTestCase(
                case_id="ex-unknown-empty",
                control_id="EX-SEC-01",
                expected_status=CheckStatus.WARN,
                expected_source="example-sec",
                rationale="Empty SECURITY.md is insufficient evidence.",
            ),
        ),
    ]

    for fixture_path, case in cases:
        result = impl.check_security_policy(fixture_path)
        entries.append(assert_check_result(result, case))

    # Also test upstream-style synthetic CheckResult through the exact same assertion helper
    upstream_case = CheckTestCase(
        case_id="upstream-testchecks-contract",
        control_id="TCS-DOC-01",
        expected_status=CheckStatus.PASS,
        expected_source="testchecks-steps",
        rationale="Demonstrates shared assertion helper on upstream control ID.",
    )
    upstream_result = CheckResult(
        control_id="TCS-DOC-01",
        status=CheckStatus.PASS,
        message="README description present.",
        evidence="file=README.md",
        source="testchecks-steps",
    )
    entries.append(assert_check_result(upstream_result, upstream_case))

    report_path = POC_ROOT / "out" / "testkit-report.json"
    payload = write_report(entries, report_path, pinned_darnit_ref=PINNED_REF)
    assert payload["total_cases"] == 4
    assert payload["passed_cases"] == 4
    assert json.loads(report_path.read_text(encoding="utf-8"))["pinned_darnit_ref"] == PINNED_REF


def test_unavailable_path_returns_warn() -> None:
    impl = ExampleSecurityImplementation()
    missing_repo = POC_ROOT / "examples" / "fixtures" / "does-not-exist"
    result = impl.check_security_policy(missing_repo)
    case = CheckTestCase(
        case_id="ex-unavailable-path",
        control_id="EX-SEC-01",
        expected_status=CheckStatus.WARN,
        expected_source="example-sec",
    )
    entry = assert_check_result(result, case)
    assert entry.passed is True


def test_status_mismatch_diagnostic_is_readable() -> None:
    impl = ExampleSecurityImplementation()
    result = impl.check_security_policy(FIXTURES_DIR / "fail")
    case = CheckTestCase(
        case_id="ex-expect-pass-on-fail",
        control_id="EX-SEC-01",
        expected_status=CheckStatus.PASS,
    )
    with pytest.raises(AssertionError, match=r"\[ex-expect-pass-on-fail\] Control EX-SEC-01 failed: status mismatch: expected pass, got fail"):
        assert_check_result(result, case)


def test_missing_evidence_is_rejected() -> None:
    bad_result = CheckResult(
        control_id="EX-SEC-01",
        status=CheckStatus.PASS,
        message="Claimed pass without evidence.",
        evidence=None,
        source="example-sec",
    )
    case = CheckTestCase(
        case_id="missing-evidence",
        control_id="EX-SEC-01",
        expected_status=CheckStatus.PASS,
        require_evidence=True,
    )
    with pytest.raises(AssertionError, match="missing or empty evidence"):
        assert_check_result(bad_result, case)


def test_no_darnit_baseline_imports() -> None:
    targets = [
        POC_ROOT / "darnit-testkit" / "src",
        POC_ROOT / "examples" / "independent-plugin" / "src",
    ]
    for root in targets:
        for py_file in root.rglob("*.py"):
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        assert not alias.name.startswith("darnit_baseline"), (
                            f"Forbidden import {alias.name} in {py_file}"
                        )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    assert not node.module.startswith("darnit_baseline"), (
                        f"Forbidden import {node.module} in {py_file}"
                    )
