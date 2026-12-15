# Darnit Plugin Testing Toolkit POC

A small, reproducible proof of concept for the OpenSSF Darnit mentorship project (*Building a Unified Framework for Software Compliance*).

## Problem

Plugin authors need a framework-neutral way to test their compliance checks against known-good, known-bad, and insufficient-evidence repositories without depending on `darnit-baseline` internals.

## Quick Start

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\verify.ps1
```

This runs the offline pytest suite (`tests/test_testkit.py`) against the pinned Darnit reference checkout (`322628525840b6b1940f1aaf731812ff1e459493`), installs `darnit-testkit` and `darnit-example-plugin` in editable mode, and writes:
- `out/testkit-report.json`
- `out/verify-output.txt`

## Architecture

```
plugin author's check
   --> test cases & fixture repos (pass / fail / unknown)
   --> Darnit public interface (ComplianceImplementation, CheckStatus, CheckResult)
   --> darnit-testkit (assertions + normalized JSON report)
```

See [DESIGN.md](DESIGN.md) for the full upstream interface map and distinction from [Issue #390](https://github.com/darnitdevorg/darnit/issues/390).

## Claim-to-Evidence Table

| Claim | Evidence File / Command | Measured Result | Limitation |
|---|---|---|---|
| Upstream `darnit_testchecks` passes in pinned env | `uv run pytest tests/darnit_testchecks/ -q` | 24 passed in 8.89s (exit 0) | Subset of upstream suite |
| `darnit-testkit` & `darnit-example-plugin` have no `darnit_baseline` imports | `tests/test_testkit.py::test_no_darnit_baseline_imports` | AST check passes | Covers POC packages only |
| Positive, negative, insufficient-evidence, and missing-evidence cases enforced | `tests/test_testkit.py` + `out/testkit-report.json` | 4/4 report cases + negative evidence test | Contract demo, not statistical |
| Offline default behavior | `tests/test_testkit.py::_block_network` | `socket.socket` blocked; all tests pass | No live GitHub/API calls |
| Expected CI behavior | Not exercised | Not run | Local Windows run only |

## Upstream References

- [Darnit repository](https://github.com/darnitdevorg/darnit)
- [Plugin packaging guide](https://github.com/darnitdevorg/darnit/blob/main/docs/packaging-plugins.md)
- [Darnit testing guide](https://github.com/darnitdevorg/darnit/blob/main/docs/getting-started/testing.md)
- [RFC-0001 (Draft)](https://github.com/darnitdevorg/darnit/blob/main/docs/rfcs/0001-core-rearchitecture.md)
- [Issue #390](https://github.com/darnitdevorg/darnit/issues/390)
- [AI Policy](https://github.com/darnitdevorg/darnit/blob/main/AI_POLICY.md) · [Contributing Guide](https://github.com/darnitdevorg/darnit/blob/main/CONTRIBUTING.md)
