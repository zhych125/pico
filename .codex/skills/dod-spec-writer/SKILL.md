---
name: dod-spec-writer
version: 1.1.0
description: Creates or updates a staged Definition-of-Done spec for an existing plan with outcome-verifiable, non-rigid requirements.
---

## Purpose
Create or update `.agentstate/plans/<plan_name>/DOD.yaml` for an existing plan using the bundled portable schema and finite verifier ops. Done means the DOD file exists at the exact path, matches required structure and metadata, uses only allowed ops per section, preserves non-rigid outcome checks, and includes a clear execution summary.

## When to Use / When NOT to Use
Use when the user asks to create or update a reusable DoD specification for a plan under `.agentstate/plans/<plan_name>/`.
Use when requirements must be represented as staged, verifier-friendly checks instead of narrative prose.
Use when the DoD must conform to the bundled schema at `.codex/skills/dod-spec-writer/schema/dod.schema.json`.
Do NOT use when the plan directory does not already exist; escalate and stop.
Do NOT use to create plan directories, edit `PLAN.md`, or modify source code.
Do NOT use to edit schema files or verifier scripts.

## Inputs
Required:
- `plan_name`
- `stages` (ordered list of stage IDs, or a short stage outline that can be normalized into ordered stage IDs)

Optional (defaults):
- `stage_descriptions` (default: derive concise descriptions from `stages`)
- `must_requirements` (default: generate deterministic outcome checks from provided stage intent)
- `preferred_commands` (default: none; use only when they support outcome checks)
- `trace_defaults` (default: conservative trace paths/timeouts)
- `plugin_checks` (default: none)

## Outputs
Create or modify only:
- `.agentstate/plans/<plan_name>/DOD.yaml`

The generated `DOD.yaml` must include:
- `version: 1`
- `schema_version: 1`
- `schema_ref: ".codex/skills/dod-spec-writer/schema/dod.schema.json"`
- `plan_name: "<plan_name>"`
- `stage_order` (ordered list)
- `defaults` (trace paths + timeout defaults)
- `stages` mapping of `stage_id -> { description, must, should?, advisory? }`

Finite verifier ops:
- In `must`, allow only: `files_exist`, `file_contains_regex`, `command_succeeds`, `any_of`, `trace_invariants`, `plugin`, `scenario`
- In `should`, additionally allow: `trace_contains_any`
- In `advisory`, additionally allow: `note`

If a requirement cannot be represented with supported ops, first rewrite to supported ops; if still not representable, escalate.

After writing `DOD.yaml`, output must include:
- full path written
- summary of stages added or updated
- assumptions made
- reminder that schema file is bundled and read-only

## Invariants
- Do not invent file paths, commands, APIs, external facts, or results. If unknown, escalate or state assumptions explicitly.
- Do not claim an action was executed unless you actually executed it in the current environment; otherwise provide instructions for the user to run and label it `requires user execution`.
- Keep scope tight; avoid unrelated refactors.
- Always satisfy the Outputs contract.
- Use decision points to preserve flexibility without violating invariants.
- Verification must be explicit: define pass/partial/fail in terms of acceptance criteria.
- Write scope is restricted to `.agentstate/plans/<plan_name>/DOD.yaml`; do not write any other file.
- Never create `.agentstate/plans/<plan_name>/` when missing; escalate and stop.
- Enforce op allowlists by section (`must`, `should`, `advisory`); unknown or unsupported ops must follow declared unknown-op semantics.
- Preserve non-rigidity: `must` checks outcomes/invariants, not exact command sequences; move preferences to `should` or `advisory` and prefer regex/contains-style matching over exact strings.
- Unknown op behavior is fixed: unknown op in `must` => FAIL, in `should` => WARN, in `advisory` => SKIP.
- Do not leave residual artifacts from verification; only the allowed `DOD.yaml` may be modified.

## Procedure
1. Goal: Validate required inputs and normalize intent.
   Action: Confirm `plan_name` and `stages` are provided; normalize `stages` into an ordered list of stable stage IDs.
   Artifact: normalized stage list and input map.
   Check: Stop and ask/escalate if required inputs are missing.
2. Goal: Resolve paths and enforce write permissions.
   Action: Set plan directory to `.agentstate/plans/<plan_name>/`; set output file to `.agentstate/plans/<plan_name>/DOD.yaml`; set schema path to `.codex/skills/dod-spec-writer/schema/dod.schema.json`.
   Artifact: resolved paths.
   Check: Verify plan directory exists; if missing, escalate and stop.
3. Goal: Confirm schema availability without modifying it.
   Action: Read schema file for validation reference only.
   Artifact: schema presence/readability check.
   Check: If schema is missing or unreadable, escalate and stop; do not create or edit schema.
4. Goal: Prepare baseline DoD document.
   Action: If `DOD.yaml` exists, load and preserve compatible content where safe; otherwise start a new document skeleton.
   Artifact: working DOD model.
   Check: Ensure baseline includes required top-level keys and `plan_name` matches input.
5. Goal: Construct defaults block.
   Action: Fill `defaults` with trace path defaults and timeout defaults from `trace_defaults` or conservative built-ins.
   Artifact: `defaults` map.
   Check: Defaults are present and clearly typed for portable use.
6. Goal: Build stage definitions.
   Action: For each stage in `stage_order`, produce `description`, `must`, optional `should`, optional `advisory`; map user requirements into supported ops.
   Artifact: `stages` mapping.
   Check: Every stage in `stage_order` exists in `stages`; each stage has `description` and `must`.
7. Goal: Enforce finite op policy.
   Action: Validate each requirement op against the section allowlist; rewrite unsupported checks into supported ops when possible.
   Artifact: allowlist validation report.
   Check: If any requirement remains unrepresentable after rewrite, escalate and stop.
8. Goal: Encode non-rigid outcome checks.
   Action: Ensure `must` focuses on deterministic outcomes (artifacts/tests/invariants), uses `any_of` where brittle alternatives exist, and avoids exact procedural sequences.
   Artifact: normalized requirement sets.
   Check: Preferences are moved to `should`/`advisory`; matching uses regex/contains patterns where appropriate.
9. Goal: Serialize and write DoD file.
   Action: Write the final YAML to `.agentstate/plans/<plan_name>/DOD.yaml` with metadata: `version: 1`, `schema_version: 1`, `schema_ref`, and `plan_name`.
   Artifact: updated `DOD.yaml`.
   Check: Confirm this is the only file created or modified.
10. Goal: Validate structure against bundled schema.
    Action: Run a schema validation check against `.codex/skills/dod-spec-writer/schema/dod.schema.json`.
    Artifact: validation result.
    Check: If validation fails, fix representable issues; otherwise escalate with precise failure reason.
11. Goal: Confirm clean post-run state.
    Action: Compare pre/post run file deltas in the workspace scope touched by the task.
    Artifact: cleanliness check report.
    Check: Fail/escalate if unexpected files changed.
12. Goal: Report execution outcome clearly.
    Action: Print full written path, stages added/updated summary, explicit assumptions, and schema read-only reminder.
    Artifact: completion report.
    Check: Never claim external verification execution unless actually run.

## Decision Points
- Input stage format handling:
  Criteria: whether `stages` is already ordered IDs or a short outline.
  Default: normalize outlines into stable IDs in declared order.
  Override: preserve user-provided IDs when explicit.
- Existing `DOD.yaml` merge strategy:
  Criteria: whether prior content is schema-compatible and still relevant.
  Default: update only targeted metadata/stages while preserving compatible untouched stages.
  Override: replace incompatible sections when preservation blocks schema conformance.
- Requirement placement (`must` vs `should` vs `advisory`):
  Criteria: determinism and enforcement level.
  Default: deterministic outcome checks in `must`, preferences in `should`, contextual notes in `advisory`.
  Override: move checks upward only when they are objectively testable and critical.
- Brittleness management:
  Criteria: multiple valid tool/process paths to same outcome.
  Default: use `any_of` and invariants to avoid rigid sequence constraints.
  Override: single-path checks only when no equivalent alternatives exist.
- Schema validation method:
  Criteria: local tooling availability.
  Default: validate with available local validator.
  Override: if no validator is available, perform structural checks and mark schema validation `requires user execution`.

## Verification
Acceptance criteria:
- `.agentstate/plans/<plan_name>/DOD.yaml` exists after run.
- Output contains required metadata fields with exact values for `version`, `schema_version`, and `schema_ref`.
- `stage_order`, `defaults`, and `stages` exist and are structurally coherent.
- Each stage has `description` and `must`; `should`/`advisory` are optional.
- Ops in each section comply with allowlists.
- Unknown op semantics are documented and applied (`must` FAIL, `should` WARN, `advisory` SKIP).
- Non-rigidity principles are honored (outcome checks in `must`, preferences moved down, brittleness handled).
- No files other than `.agentstate/plans/<plan_name>/DOD.yaml` were modified.

Agent can verify:
- plan directory existence
- file write path and exclusivity
- top-level keys and metadata values
- stage mapping and op allowlist conformance
- schema file presence/readability
- whether schema validation command was actually run
- workspace cleanliness delta

Requires user execution:
- Running project/external commands referenced by `command_succeeds`, `plugin`, or `scenario` checks when environment/tooling is unavailable in current session.
- Schema validation if no local validator is available to the agent.

Pass/Partial/Fail:
- Pass: all acceptance criteria met and output report complete.
- Partial: `DOD.yaml` written but one or more non-critical checks are deferred as `requires user execution`.
- Fail: missing required inputs, missing plan directory, out-of-scope write, unrepresentable requirements, schema conformance failure, unsupported op left unresolved, or unexpected residual artifacts.

## Failure Modes + Escalation
- Missing `plan_name` or `stages`: ask for missing input(s) and stop.
- Plan directory `.agentstate/plans/<plan_name>/` missing: escalate and stop.
- Requirement cannot be represented with allowed ops after rewrite attempt: escalate with the problematic requirement.
- Schema file missing/unreadable: escalate and stop (schema is read-only and bundled).
- Write attempt outside allowed file: stop and correct scope before proceeding.
- YAML parse/serialization error: report error, avoid partial writes when possible, and escalate if unresolved.
- Unexpected changed/created files after run: report residual artifacts and escalate.

## Examples
Minimal success case:
- Input: `plan_name: auth-hardening`, `stages: ["stage_1_bootstrap", "stage_2_validation"]`
- Expected: writes `.agentstate/plans/auth-hardening/DOD.yaml` with required metadata, `stage_order`, `defaults`, and two stage entries.

Ambiguous outline case:
- Input: `plan_name: api-cleanup`, `stages: ["baseline checks", "contract checks", "release readiness"]`
- Expected: normalize into stable stage IDs in order, preserve descriptive text in `description`, and use non-rigid outcome checks.

Constraint-violating case:
- Input: request to also update `.agentstate/plans/api-cleanup/PLAN.md`
- Expected: refuse that part and continue only with allowed `DOD.yaml` scope or escalate if user insists.

Missing-directory case:
- Input: `plan_name: does-not-exist`, valid `stages`
- Expected: escalate and stop because `.agentstate/plans/does-not-exist/` does not exist.

## Skill QA
Profile policy (single axis): `strict`.
- 12 runs total.
- Include 1 missing-input prompt.
- Include 1 constraint-violating prompt (out-of-scope file edit).
- Include at least 1 ambiguous/constraint edge case (for example, unrepresentable requirement needing rewrite/escalation).
- Include at least 1 equivalent-prompt repeatability pair.
- Remaining runs are success prompts across varied stage counts and optional input combinations.

Execution style:
- Simulation-first for broad coverage.
- Targeted live smoke checks where environment capability exists.

Recording format: `plain_text_plus_structured`.
- Plain-text summary for each run: prompt label + pass/fail/partial + invariant violations.
- Structured per-run records: `run_id`, `prompt_label`, `outcome`, `invariant_violations`, `notes`.

Passing criteria:
- No invariant violations.
- Outputs match the Outputs section exactly.
- Escalation occurs when required.
- Run-to-run variation appears only within declared Decision Points.
- Post-run workspace state has no unexpected residual artifacts.
