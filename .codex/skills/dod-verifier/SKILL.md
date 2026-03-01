---
name: dod-verifier
version: 1.1.0
description: Verifies a plan stage against its DoD spec using schema validation and a deterministic verifier command in read-only mode.
---

## Purpose
Verify a plan stage against its DoD spec by running deterministic checks (schema validation plus a skill-bundled verifier command) and reporting PASS/FAIL without modifying any files. Done means required inputs are validated, the DoD and schema are resolved read-only, schema validation is performed, verifier command execution is attempted, PASS/FAIL is derived solely from verifier exit code, and required report fields are printed.

## When to Use / When NOT to Use
Use when the user needs stage-level DoD verification for an existing plan.
Use when a deterministic PASS/FAIL gate is needed from schema validation and the skill-bundled verifier script.
Do NOT use for authoring or editing DoD files.
Do NOT use when write operations are requested.
Do NOT use when required inputs are missing; ask first.

## Inputs
Required:
- `plan_name`
- `stage_id`

If either required input is missing, ask for missing input(s) and stop.

Optional (defaults):
- `dod_path` (default: `.agentstate/plans/<plan_name>/DOD.yaml`)
- `trace_override` (default: none)
- `schema_override` (default: none)
- `verifier_cmd_override` (default: `uv run --project .codex/skills/dod-verifier --no-sync python .codex/skills/dod-verifier/scripts/verify.py --dod <DOD.yaml> --stage <stage_id>`)

## Outputs
No file changes are permitted.

Always print:
- `plan_name`
- `stage_id`
- `dod_path` used
- `schema_path` used
- exact verifier command executed
- `PASS` or `FAIL`

On `FAIL`, also print:
- key verifier error lines
- suggested next loop:
  - implementation failure: suggest executor/fix loop
  - DoD expressibility issue: suggest updating DoD via `dod-spec-writer` with review

## Invariants
- Do not invent file paths, commands, APIs, external facts, or results. If unknown, escalate or state assumptions explicitly.
- Do not claim an action was executed unless you actually executed it in the current environment; otherwise provide instructions for the user to run and label it `requires user execution`.
- Keep scope tight; avoid unrelated refactors.
- Always satisfy the Outputs contract.
- Use decision points to preserve flexibility without violating invariants.
- Verification must be explicit: define pass/partial/fail in terms of acceptance criteria.
- Enforce strict read-only behavior: do not create, modify, or delete files.
- Do not apply patches or edit DoD/schema/verifier files.
- Do not reinterpret unknown ops; unknown ops in `must` are FAIL per verifier contract.
- PASS/FAIL must be decided solely from verifier command exit code (`0 => PASS`, non-zero => FAIL).

## Procedure
1. Goal: Validate required inputs.
   Action: Confirm `plan_name` and `stage_id` are present.
   Artifact: validated input map.
   Check: If missing, ask for missing input(s) and stop.
2. Goal: Resolve DoD path read-only.
   Action: Use `dod_path` if provided; otherwise use `.agentstate/plans/<plan_name>/DOD.yaml`.
   Artifact: resolved `dod_path`.
   Check: If file does not exist, escalate and stop.
3. Goal: Load DoD metadata.
   Action: Read DoD YAML and extract `schema_ref`.
   Artifact: parsed DoD metadata.
   Check: If YAML cannot be read/parsed, report FAIL and stop.
4. Goal: Resolve schema path.
   Action: If `schema_override` is provided, use it; else use DoD `schema_ref`; if DoD `schema_ref` is missing/empty, fallback to `.codex/skills/dod-spec-writer/schema/dod.schema.json`.
   Artifact: resolved `schema_path`.
   Check: Ensure schema file exists; if missing, report FAIL and stop.
5. Goal: Validate DoD structure against schema.
   Action: Run schema validation in read-only mode.
   Artifact: schema validation result.
   Check: If validation fails, report FAIL and stop.
6. Goal: Build verifier command deterministically.
   Action: Use `verifier_cmd_override` if provided; otherwise construct `uv run --project .codex/skills/dod-verifier --no-sync python .codex/skills/dod-verifier/scripts/verify.py --dod <dod_path> --stage <stage_id>`.
   Artifact: base verifier command.
   Check: Command string includes resolved DoD path and stage ID.
7. Goal: Apply optional trace override safely.
   Action: If `trace_override` is provided, append `--trace <trace_override>` (or equivalent supported form).
   Artifact: final verifier command candidate.
   Check: If verifier does not support trace flag, continue without requiring trace and note the fallback.
8. Goal: Execute verifier command.
   Action: Run the final verifier command and capture stdout/stderr/exit code.
   Artifact: execution transcript + exit code.
   Check: If command execution is not possible in this environment, provide explicit `requires user execution` command and stop as `partial`.
9. Goal: Determine outcome.
   Action: Set status solely from exit code.
   Artifact: PASS/FAIL decision.
   Check: Exit code `0 => PASS`; non-zero => FAIL.
10. Goal: Print standardized report.
    Action: Output required fields (`plan_name`, `stage_id`, `dod_path`, `schema_path`, command, PASS/FAIL). On FAIL, include key error lines and suggested next loop.
    Artifact: final verification report.
    Check: Report includes no fabricated execution claims.

## Decision Points
- DoD path selection:
  Criteria: optional override provided.
  Default: `.agentstate/plans/<plan_name>/DOD.yaml`.
  Override: use `dod_path` when explicitly provided.
- Schema path selection:
  Criteria: explicit override and DoD metadata availability.
  Default: use `schema_override` if provided, else DoD `schema_ref`, else bundled fallback.
  Override: none beyond explicit inputs.
- Verifier command selection:
  Criteria: explicit override provided.
  Default: `uv run --project .codex/skills/dod-verifier --no-sync python .codex/skills/dod-verifier/scripts/verify.py --dod <DOD.yaml> --stage <stage_id>`.
  Override: use `verifier_cmd_override` as-is.
- Runtime preparation:
  Criteria: verifier project dependencies are unavailable in the local uv environment.
  Default: run verifier through the skill-local project with `uv run --project .codex/skills/dod-verifier ...`.
  Override: provide `requires user execution` setup commands (`uv sync --project .codex/skills/dod-verifier`) before retrying.
- Trace flag behavior:
  Criteria: `trace_override` provided and verifier support.
  Default: append trace when supported.
  Override: skip trace if unsupported and record this in notes.

## Verification
Acceptance criteria:
- Required inputs are enforced (`plan_name`, `stage_id`).
- DoD path is resolved and existing before execution.
- Schema path is resolved and existing before validation.
- DoD schema validation is performed and must pass before verifier execution.
- Verifier command is executed read-only when possible.
- PASS/FAIL is determined solely from verifier exit code (`0` pass, non-zero fail).
- Output always includes required fields and exact executed command.

Agent can verify:
- path resolution and existence checks
- schema validation command result
- verifier command execution result and exit code
- PASS/FAIL mapping logic and report format

Requires user execution:
- schema validation or verifier command execution when runtime/tooling is unavailable in current environment
- any manual reproduction commands needed after a blocked execution

Pass/Partial/Fail:
- Pass: schema validation succeeds, verifier executes, exit code is `0`, and required report fields are complete.
- Partial: command execution is blocked by environment; provide exact `requires user execution` commands and expected PASS/FAIL interpretation rules.
- Fail: missing inputs, missing DoD/schema, schema validation failure, verifier non-zero exit, or required output fields omitted.

## Failure Modes + Escalation
- Missing `plan_name` or `stage_id`: ask for missing input(s) and stop.
- DoD file missing: escalate and stop.
- Schema file missing/unreadable: report FAIL and stop.
- DoD fails schema validation: report FAIL and stop.
- Verifier command unavailable or cannot execute: mark `requires user execution`, return `partial`, and provide exact command.
- Verifier project dependencies unavailable: mark `requires user execution` with setup commands, then provide the exact retry command.
- Verifier returns non-zero: report FAIL with key error lines and next-step guidance.
- Requests to edit files while verifying: refuse and keep read-only scope.

## Examples
Minimal success case:
- Input: `plan_name: auth-hardening`, `stage_id: stage_2_validation`
- Expected: DoD + schema validated, verifier executed, PASS/FAIL printed with required fields.

Missing-input case:
- Input: `plan_name: auth-hardening`
- Expected: ask for missing `stage_id` and stop.

Missing-dod case:
- Input: `plan_name: unknown-plan`, `stage_id: stage_1`
- Expected: escalate/stop because DoD file is missing.

Failure-report case:
- Input: valid plan/stage but verifier exits non-zero.
- Expected: FAIL report with key error lines and guidance to either fix implementation or update DoD via `dod-spec-writer` with review.

## Skill QA
Profile policy (single axis): `standard`.
- 8 runs total.
- Include 1 missing-input prompt.
- Include 1 constraint-violating prompt (requesting file edits).
- Include at least 1 equivalent-prompt repeatability pair.
- Remaining runs are success/failure prompts covering DoD path override, schema override, and verifier override behaviors.

Execution style:
- Simulation-first for broad coverage.
- Targeted live smoke checks where environment capability exists.

Recording format: `plain_text_plus_structured`.
Passing criteria:
- No invariant violations.
- Outputs match the Outputs section exactly.
- PASS/FAIL derives only from verifier exit code when executed.
- `requires user execution` is used when commands cannot run.
- No unexpected residual artifacts are produced.
