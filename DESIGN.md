# Design Note: Darnit Plugin Testing Toolkit POC

**Date:** 2026-12-15  
**Pinned Upstream:** `darnitdevorg/darnit` @ `322628525840b6b1940f1aaf731812ff1e459493` (`main`)

## 1. User, Problem, and Scope

- **User:** Compliance plugin authors writing checks for Darnit.
- **Problem:** Plugin authors need a simple, framework-neutral way to test their checks against known-good, known-bad, and insufficient-evidence repositories without depending on `darnit-baseline` internals.
- **Scope:** A lightweight `darnit-testkit` package, an independent example plugin (`darnit-example-plugin`), synthetic fixture repositories (`pass`, `fail`, `unknown`), and a one-command offline verification suite.
- **Non-goals:** Implementing RFC-0001, replacing `darnit-baseline`, building an agent-consumer conformance suite (Issue #390), or requiring live LLM/network calls.

## 2. Distinction from Issue #390

Issue #390 (*agent-agnostic consumer conformance suite*) defines what an AI agent or external consumer must return when consuming Darnit outputs. This POC (`darnit-testkit`) serves **plugin authors** testing their own compliance checks and evidence contracts against known input repositories.

## 3. Architecture

```
plugin author's check
   --> test cases and fixture repositories (pass / fail / unknown)
   --> Darnit public interface (ComplianceImplementation, CheckStatus, CheckResult)
   --> darnit-testkit (assertions + normalized JSON/Markdown report)
   --> author decision
```

## 4. Upstream Interface Map (from pinned source)

| Question | Pinned Source Path & Symbol |
|---|---|
| Protocol/base class | `packages/darnit/src/darnit/core/plugin.py` -> `ComplianceImplementation` (`@runtime_checkable` `Protocol`) and `ControlSpec` |
| Plugin registration & discovery | `packages/darnit/src/darnit/core/discovery.py` -> `discover_implementations()` via `entry_points(group="darnit.implementations")` and `darnit.frameworks` |
| Control declaration & loading | `darnit.config.merger.load_framework_config()` and `darnit.config.load_controls_from_framework()` from TOML |
| Check result statuses & evidence | `packages/darnit/src/darnit/core/models.py` -> `CheckStatus` (`PASS`, `FAIL`, `WARN`, `NA`, `ERROR`) and `CheckResult` (`control_id`, `status`, `message`, `level`, `details`, `evidence`, `source`) |
| Core vs standard-specific | Core: `darnit` (`darnit-core`); Standard-specific: `darnit-baseline`, `darnit-testchecks`, `darnit-hello`, etc. |
| Boundary violation | Any import of `darnit_baseline.*` inside `darnit_testkit` or `darnit_example_plugin` |

## 5. Case Format & Constraints

Each test case specifies:
- `case_id`: unique identifier
- `control_id`: control under test
- `fixture`: path or builder for a temporary repository (including paths with spaces)
- `expected_status`: `CheckStatus` (`PASS`, `FAIL`, `WARN`, `NA`, `ERROR`)
- `require_evidence`: boolean (if true, `evidence` must be non-empty; missing/malformed evidence fails)
- `rationale`: short explanation of why that result is expected

**Constraint:** The fixture count is a contract demonstration, not a statistical estimate of production false-positive or false-negative rates.
