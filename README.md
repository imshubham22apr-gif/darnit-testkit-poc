# Darnit Plugin Testing Toolkit POC

A standalone, reproducible proof of concept for the OpenSSF Darnit mentorship project (*Building a Unified Framework for Software Compliance*). It demonstrates how a compliance plugin author can test checks against known-good, known-bad, and insufficient-evidence repositories using Darnit's public contracts—without depending on `darnit-baseline` internals or network access.

## Table of Contents

- [1. The Problem in Plain Language](#1-the-problem-in-plain-language)
- [2. What This POC Proves and Does Not Prove](#2-what-this-poc-proves-and-does-not-prove)
- [3. Quick Start](#3-quick-start)
- [4. Architecture](#4-architecture)
- [5. Repository Map](#5-repository-map)
- [6. Terms and Upstream API Map](#6-terms-and-upstream-api-map)
- [7. Plugin Author Walkthrough](#7-plugin-author-walkthrough)
- [8. Case Matrix](#8-case-matrix)
- [9. Test Toolkit API Reference](#9-test-toolkit-api-reference)
- [10. Baseline Independence](#10-baseline-independence)
- [11. Issue #390 and RFC-0001 Context](#11-issue-390-and-rfc-0001-context)
- [12. Verification and Measured Results](#12-verification-and-measured-results)
- [13. Failure Behavior and Troubleshooting](#13-failure-behavior-and-troubleshooting)
- [14. Security and Privacy](#14-security-and-privacy)
- [15. Known Limits and Next Steps](#15-known-limits-and-next-steps)
- [16. Extending the POC](#16-extending-the-poc)
- [17. References](#17-references)

---

## 1. The Problem in Plain Language

Darnit separates its core framework (`darnit-core`) from standard-specific compliance plugins (such as `darnit-baseline`). However, plugin authors still need a simple, repeatable way to answer three questions before shipping a check:

1. Does my check pass when the required evidence is present?
2. Does it fail when the evidence proves non-compliance?
3. When evidence is missing or unreadable, does it stay non-passing (`WARN`/`FAIL`) instead of silently passing?

Without a shared, framework-neutral test toolkit, each plugin author either reinvents temporary-repo helpers or couples their tests to `darnit-baseline` internals.

## 2. What This POC Proves and Does Not Prove

- **Proves:** A small `darnit-testkit` package can test both an independent third-party-style plugin (`darnit-example-plugin`) and an upstream implementation (`CustomStepsImplementation` from `darnit-testchecks`) against Darnit's `ComplianceImplementation`, `CheckStatus`, and `CheckResult` contracts, offline, with zero `darnit_baseline` imports.
- **Does not prove:** Statistical reliability rates (false-positive/false-negative rates), full RFC-0001 rearchitecture, agent-consumer conformance (Issue #390), Linux/macOS execution, or live GitHub Actions CI execution.

## 3. Quick Start

**Prerequisites (tested):** Windows, Git (`2.51.0.windows.1`), Python (`3.11.9` system / `3.12.14` uv venv), `uv` (`0.12.7`).

```powershell
git clone https://github.com/imshubham22apr-gif/darnit-testkit-poc.git
cd darnit-testkit-poc
powershell -ExecutionPolicy Bypass -File .\scripts\verify.ps1
```

`scripts/verify.ps1` automatically clones `darnit` at pinned commit `322628525840b6b1940f1aaf731812ff1e459493` into `.cache/darnit-ref` (if a sibling `..\darnit-ref` is not already present), installs `darnit-testkit` and `darnit-example-plugin` in editable mode (`--no-deps`), runs `pytest tests/test_testkit.py -v`, and writes:
- [out/testkit-report.json](out/testkit-report.json)
- [out/verify-output.txt](out/verify-output.txt)

Expected exit code: `0` (`8 passed`).

## 4. Architecture

```mermaid
flowchart LR
  A["Plugin Author Check"] --> B["Fixture Repos (pass / fail / unknown)"]
  B --> C["Darnit Public Interface (ComplianceImplementation, CheckResult)"]
  C --> D["darnit-testkit (assert_check_result, write_report)"]
  D --> E["out/testkit-report.json"]
```

- **Plugin Author Check:** Implements `ComplianceImplementation` and returns `CheckResult`.
- **Fixture Repos:** Synthetic directories (`examples/fixtures/pass`, `fail`, `unknown`) or temporary repos created via `create_temp_repo()`.
- **Darnit Public Interface:** `darnit.core.plugin.ComplianceImplementation`, `darnit.core.models.CheckStatus`, `darnit.core.models.CheckResult`, and `darnit.core.discovery.discover_implementations()`.
- **darnit-testkit:** Validates status, non-empty `evidence`, and `source`, and emits `out/testkit-report.json`.

## 5. Repository Map

| Path | Purpose |
|---|---|
| [darnit-testkit/](darnit-testkit/) | Framework-neutral author-facing test toolkit (`CheckTestCase`, assertions, temp repo helpers, JSON reporter) |
| [examples/independent-plugin/](examples/independent-plugin/) | Minimal third-party-style plugin (`darnit-example-plugin`) with `example.toml` and `EX-SEC-01` |
| [examples/fixtures/](examples/fixtures/) | Synthetic `pass/`, `fail/`, and `unknown/` repositories |
| [tests/test_testkit.py](tests/test_testkit.py) | Offline pytest suite (8 tests: fixtures, discovery, protocol, report, negative evidence, import boundary) |
| [scripts/verify.ps1](scripts/verify.ps1) | Clean-clone verification runner |
| [out/](out/) | Captured `testkit-report.json` and `verify-output.txt` |
| [DESIGN.md](DESIGN.md) | Upstream interface map and design choices |
| [pinned-sources.json](pinned-sources.json) | Pinned upstream commit SHA and tool versions |
| [docs/evidence/claim-to-evidence.md](docs/evidence/claim-to-evidence.md) | Claim-to-evidence traceability table |

## 6. Terms and Upstream API Map

| Term | Pinned Darnit Symbol / Location |
|---|---|
| **Plugin Implementation** | `darnit.core.plugin.ComplianceImplementation` (`@runtime_checkable` `Protocol`) |
| **Discovery** | `darnit.core.discovery.discover_implementations()` via `entry_points(group="darnit.implementations")` |
| **Control** | `darnit.core.plugin.ControlSpec` loaded from TOML |
| **Check Status** | `darnit.core.models.CheckStatus` (`PASS`, `FAIL`, `WARN`, `NA`, `ERROR`) |
| **Check Result** | `darnit.core.models.CheckResult` (`control_id`, `status`, `message`, `level`, `details`, `evidence`, `source`) |

## 7. Plugin Author Walkthrough

1. **Declare the plugin entry points** in `pyproject.toml` (see [examples/independent-plugin/pyproject.toml](examples/independent-plugin/pyproject.toml)):
   - `darnit.implementations`: `example-sec = "darnit_example_plugin:register"`
   - `darnit.frameworks`: `example-sec = "darnit_example_plugin:get_framework_path"`
2. **Define controls** in [example.toml](examples/independent-plugin/src/darnit_example_plugin/example.toml) (`EX-SEC-01`).
3. **Implement `ComplianceImplementation`** in [implementation.py](examples/independent-plugin/src/darnit_example_plugin/implementation.py) returning `CheckResult` with explicit `evidence`.
4. **Write test cases** in [tests/test_testkit.py](tests/test_testkit.py) using `CheckTestCase` and `assert_check_result()`.

## 8. Case Matrix

| Case ID | Fixture | Expected Status | Actual Status | Evidence Summary |
|---|---|---|---|---|
| `ex-pass` | `examples/fixtures/pass` | `pass` | `pass` | `file=SECURITY.md; contact_found=true` |
| `ex-fail` | `examples/fixtures/fail` | `fail` | `fail` | `file=SECURITY.md; missing_contact=true` |
| `ex-unknown-empty` | `examples/fixtures/unknown` | `warn` | `warn` | `empty_file=SECURITY.md` |
| `upstream-testchecks-contract` | Synthetic `CheckResult` | `pass` | `pass` | `file=README.md` |
| `ex-unavailable-path` | Non-existent path | `warn` | `warn` | `unavailable_path=...` |
| `missing-evidence` | `evidence=None` | Rejected (`AssertionError`) | Rejected | Raises `missing or empty evidence` |

## 9. Test Toolkit API Reference

Defined in [darnit-testkit/src/darnit_testkit/__init__.py](darnit-testkit/src/darnit_testkit/__init__.py):

- `create_temp_repo(files: dict[str, str], prefix: str = "darnit test repo ") -> Path`: Creates a temporary repo (supports spaces in path).
- `cleanup_temp_repo(path: Path) -> None`: Safely removes the temporary repo.
- `assert_check_result(result: CheckResult, case: CheckTestCase) -> CaseReportEntry`: Verifies `CheckResult` type, `status`, non-empty `evidence` (when `require_evidence=True`), and optional `source`.
- `assert_is_compliance_plugin(impl: Any) -> None`: Verifies `isinstance(impl, ComplianceImplementation)`.
- `write_report(entries, output_path, pinned_darnit_ref, note=...) -> dict`: Writes `out/testkit-report.json`.

## 10. Baseline Independence

`tests/test_testkit.py::test_no_darnit_baseline_imports` parses all Python files in `darnit-testkit/src` and `examples/independent-plugin/src` using `ast.parse` and fails if any `import` or `from ... import` starts with `darnit_baseline`. This proves the POC packages are Baseline-independent; it does not claim all of upstream Darnit is Baseline-independent.

## 11. Issue #390 and RFC-0001 Context

- **[Issue #390](https://github.com/darnitdevorg/darnit/issues/390):** Targets an agent-agnostic *consumer conformance* suite.
- **[RFC-0001](https://github.com/darnitdevorg/darnit/blob/main/docs/rfcs/0001-core-rearchitecture.md):** Marked **Draft — open for community comment** at the research snapshot.
- **This POC:** Targets *plugin authors* testing their own checks against known repositories, complementing rather than duplicating Issue #390.

## 12. Verification and Measured Results

| Suite | Command | Result |
|---|---|---|
| Upstream `darnit_testchecks` | `uv run pytest tests/darnit_testchecks/ -q` | 24 passed in 8.89s (exit 0) |
| POC offline suite | `powershell -ExecutionPolicy Bypass -File .\scripts\verify.ps1` | 8 passed in 1.04s (exit 0) |
| GitHub Actions CI | [.github/workflows/ci.yml](.github/workflows/ci.yml) | Previous run [49553522896](https://github.com/imshubham22apr-gif/darnit-testkit-poc/actions/runs/49553522896) failed before tests due to an invalid `astral-sh/setup-uv` SHA; fixed to `v5.4.2` (`d4b2f3b6ecc6e67c4457f6d3e41ec42d3d0fcb86`), **needs a new CI run** after push |

## 13. Failure Behavior and Troubleshooting

- **Status mismatch:** `assert_check_result` raises `AssertionError` with `[case_id] Control <id> failed: status mismatch: expected ..., got ...`.
- **Missing evidence:** Raises `AssertionError` with `missing or empty evidence`.
- **Network blocked:** `_block_network` monkeypatches `socket.socket` in `tests/test_testkit.py` so any accidental network call fails immediately.

## 14. Security and Privacy

All fixtures are synthetic (`SECURITY.md` examples). No credentials, tokens, or LLM APIs are used, and default tests run offline.

## 15. Known Limits and Next Steps

- Contract demonstration only; not a statistical reliability study.
- Verified locally on Windows 11; Linux/macOS and GitHub Actions CI have not been executed.

## 16. Extending the POC

1. Add a new fixture directory under `examples/fixtures/`.
2. Add a `CheckTestCase` in `tests/test_testkit.py`.
3. Run `.\scripts\verify.ps1` and inspect `out/testkit-report.json`.

## 17. References

- [Darnit repository](https://github.com/darnitdevorg/darnit)
- [Plugin packaging guide](https://github.com/darnitdevorg/darnit/blob/main/docs/packaging-plugins.md)
- [Darnit testing guide](https://github.com/darnitdevorg/darnit/blob/main/docs/getting-started/testing.md)
- [RFC-0001](https://github.com/darnitdevorg/darnit/blob/main/docs/rfcs/0001-core-rearchitecture.md)
- [Issue #390](https://github.com/darnitdevorg/darnit/issues/390)
- [AI Policy](https://github.com/darnitdevorg/darnit/blob/main/AI_POLICY.md) · [Contributing Guide](https://github.com/darnitdevorg/darnit/blob/main/CONTRIBUTING.md)
