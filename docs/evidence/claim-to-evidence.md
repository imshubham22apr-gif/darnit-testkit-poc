# Claim-to-Evidence Inventory

Every claim in [README.md](../../README.md) is backed by a reproducible command, test, pinned source, or captured output below.

| Claim | Evidence File / Command | Measured Result | Limitation |
|---|---|---|---|
| Pinned Darnit upstream ref matches `322628525840b6b1940f1aaf731812ff1e459493` | `pinned-sources.json` + `git rev-parse HEAD` in `darnit-ref` | Exact match | Single pinned commit |
| Upstream `darnit_testchecks` subset passes | `uv run pytest tests/darnit_testchecks/ -q` | 24 passed in 8.89s (exit 0) | Subset of upstream suite |
| `darnit-testkit` and `darnit-example-plugin` have zero `darnit_baseline` imports | `tests/test_testkit.py::test_no_darnit_baseline_imports` | AST check passed | Covers POC packages only, not all of Darnit |
| Positive (`PASS`), negative (`FAIL`), and insufficient-evidence (`WARN`) cases work | `tests/test_testkit.py::test_example_plugin_cases_and_emit_report`, `test_unavailable_path_returns_warn` | Passed; 4/4 cases in `out/testkit-report.json` | Contract demo, not statistical |
| Missing/malformed evidence is rejected | `tests/test_testkit.py::test_missing_evidence_is_rejected` | `AssertionError` raised | Synthetic negative test |
| Failing test produces readable diagnostic | `tests/test_testkit.py::test_status_mismatch_diagnostic_is_readable` | Matches case ID, control ID, expected vs actual | Unit test |
| Default tests run offline | `tests/test_testkit.py::_block_network` | `socket.socket` monkeypatched; 8/8 pass | Local Windows run only |
| CI workflow | `.github/workflows/ci.yml` | Not executed on GitHub Actions | Unexercised in CI |
