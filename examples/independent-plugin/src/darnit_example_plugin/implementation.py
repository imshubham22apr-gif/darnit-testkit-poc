"""Independent example ComplianceImplementation without darnit-baseline."""

from __future__ import annotations

from pathlib import Path

from darnit.core.models import CheckResult, CheckStatus


class ExampleSecurityImplementation:
    """Minimal ComplianceImplementation for testing plugin-author workflows."""

    name = "example-sec"
    display_name = "Example Security Policy"
    version = "0.1.0"
    spec_version = "example-v1"

    def get_framework_config_path(self) -> Path | None:
        return Path(__file__).parent / "example.toml"

    def check_security_policy(self, repo_path: Path) -> CheckResult:
        """Check EX-SEC-01: SECURITY.md must exist and include a contact."""
        if not repo_path.exists() or not repo_path.is_dir():
            return CheckResult(
                control_id="EX-SEC-01",
                status=CheckStatus.WARN,
                message="Repository path is unavailable; cannot evaluate.",
                level=1,
                evidence=f"unavailable_path={repo_path}",
                source=self.name,
            )

        sec_file = repo_path / "SECURITY.md"
        if not sec_file.is_file():
            return CheckResult(
                control_id="EX-SEC-01",
                status=CheckStatus.FAIL,
                message="SECURITY.md is missing.",
                level=1,
                evidence="missing_file=SECURITY.md",
                source=self.name,
            )

        text = sec_file.read_text(encoding="utf-8", errors="replace").strip()
        if not text:
            return CheckResult(
                control_id="EX-SEC-01",
                status=CheckStatus.WARN,
                message="SECURITY.md is empty; insufficient evidence.",
                level=1,
                evidence="empty_file=SECURITY.md",
                source=self.name,
            )

        if "@" not in text and "https://" not in text:
            return CheckResult(
                control_id="EX-SEC-01",
                status=CheckStatus.FAIL,
                message="SECURITY.md has no reporting contact.",
                level=1,
                evidence="file=SECURITY.md; missing_contact=true",
                source=self.name,
            )

        return CheckResult(
            control_id="EX-SEC-01",
            status=CheckStatus.PASS,
            message="SECURITY.md exists with a reporting contact.",
            level=1,
            evidence="file=SECURITY.md; contact_found=true",
            source=self.name,
        )
