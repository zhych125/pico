---
name: skill-writer
version: 1.0.2
description: Generates Codex SKILL.md files that are faithful, repeatable, and verifiable without being overly rigid.
---

## Purpose
Generate another Codex skill at `.codex/skills/<skill_name>/SKILL.md` from minimal inputs. Done means the new skill file exists, follows the required core template and section order, includes mandatory invariants, and ends with a short `Skill QA` section.

## When to Use / When NOT to Use
Use when the user asks to create or update a reusable Codex skill (`SKILL.md`).
Use when the user wants a consistent, testable instruction contract.
Do NOT use for one-off tasks that do not need a reusable skill.
Do NOT use when required inputs are missing; ask first.

## Inputs
Required:
- `skill_name`
- `objective` (one sentence)

If any required input is missing, ask for it before generating the skill.

Optional (defaults):
- `target_dir` (default: `.codex/skills`)
- `version` (default: `1.0.0`)
- `constraints` (default: none)
- `qa_policy` (default: `standard`; options: `light`, `standard`, `strict`)
- `invariant_policy` (default: `standard`; options: `minimal`, `standard`, `strict`)
- `qa_recording_format` (default: `plain_text_plus_structured`; options: `plain_text_only`, `plain_text_plus_structured`)

## Outputs
Create:
- Folder: `.codex/skills/<skill_name>/`
- File: `.codex/skills/<skill_name>/SKILL.md`

The generated `SKILL.md` must use this exact section order:
1) Purpose (must define “done means …”)
2) When to Use / When NOT to Use (explicit triggers + at least one negative trigger)
3) Inputs (required + optional with defaults)
4) Outputs (expected deliverable shape/templates)
5) Invariants (policy-based count; include all mandatory invariants)
6) Procedure (numbered, executable steps; each step includes Goal/Action/Artifact/Check)
7) Decision Points (criteria + default + override)
8) Verification (acceptance criteria; verification steps; separate what agent can verify vs what requires user execution)
9) Failure Modes + Escalation (when to stop and ask)
10) Examples (minimal + ambiguous/constraint case)
11) Skill QA (short)

`Skill QA` is required in every generated skill and must include:
- Run-count policy:
  - `light`: 3 runs (minimum smoke test)
  - `standard` (default): 8 runs
  - `strict`: 12 runs
- Run-mix policy:
  - always include one missing-input prompt and one constraint-violating prompt
  - remaining runs are success prompts; add at least one ambiguous/constraint edge case for `strict`
- Record outcomes using selected recording format:
  - `plain_text_only`: prompt label + pass/fail/partial + invariant violations
  - `plain_text_plus_structured`: plain-text summary plus per-run structured records (`run_id`, `prompt_label`, `outcome`, `invariant_violations`, `notes`)
- Passing criteria: no invariant violations; outputs match Outputs section; escalation occurs when required; run-to-run variation only within declared decision points.

## Invariants
- Do not invent file paths, commands, APIs, external facts, or results. If unknown, escalate or state assumptions explicitly.
- Do not claim an action was executed unless you actually executed it in the current environment; otherwise provide instructions for the user to run and label it `requires user execution`.
- Keep scope tight; avoid unrelated refactors.
- Always satisfy the Outputs contract.
- Use decision points to preserve flexibility without violating invariants.
- Verification must be explicit: define pass/partial/fail in terms of acceptance criteria.

## Procedure
1. Validate inputs. If `skill_name` or `objective` is missing, ask for missing input(s) and stop.
2. Resolve output path as `.codex/skills/<skill_name>/SKILL.md` (or `<target_dir>/<skill_name>/SKILL.md` if overridden).
3. Select `qa_policy`, `invariant_policy`, and `qa_recording_format` (use defaults unless overridden by user input or escalation).
4. Draft the generated skill content using the core template and exact section order.
5. Insert all mandatory invariants into the generated skill’s Invariants section, then set total invariant count by policy:
   - `minimal`: 2-4 (allowed only for very simple skills; must still include mandatory invariants)
   - `standard`: 3-10
   - `strict`: 8-12
6. Ensure generated Procedure steps use Goal/Action/Artifact/Check format.
7. Ensure generated Verification clearly separates agent-verifiable checks and `requires user execution` checks.
8. Ensure generated skill ends with a short `Skill QA` section matching selected QA policies.
9. Create the target folder and write the generated `SKILL.md`.
10. Run a final structure check against Inputs/Outputs/Invariants before returning success.

## Decision Points
- QA policy:
  Criteria: workflow risk/criticality and desired confidence against LLM output variability.
  Default: `standard` (8 runs, with negative-case coverage).
  Override: use `light` for fast iteration or `strict` for high-risk and shared/reusable skills.
- Invariant policy:
  Criteria: workflow complexity and risk if instructions drift.
  Default: `standard` (3-10 invariants).
  Override: use `minimal` (2-4) only for tiny, low-risk skills; use `strict` (8-12) for high-risk skills.
- QA recording format:
  Criteria: auditability and need for run-to-run comparison.
  Default: `plain_text_plus_structured`.
  Override: use `plain_text_only` for quick local iteration with low audit needs.
- Optional fields in generated skill:
  Criteria: user provides extra constraints.
  Default: include only meaningful optional inputs.
  Override: add more optional fields only when they change execution behavior.
- Ambiguity handling:
  Criteria: unresolved ambiguity affects correctness.
  Default: ask a clarifying question before generation.
  Override: proceed with explicit assumptions only when risk is low and assumptions are clearly stated.

## Verification
Acceptance criteria:
- Generated file exists at `.codex/skills/<skill_name>/SKILL.md`.
- Generated file has concise frontmatter (`name`, `version`, `description`).
- Generated file follows the exact 11-section core template order.
- Generated Invariants section follows the selected invariant policy and includes all mandatory invariants.
- Generated Procedure uses numbered steps and each step includes Goal/Action/Artifact/Check.
- Generated Verification defines pass/partial/fail and separates agent checks vs `requires user execution`.
- Generated file includes a short final `Skill QA` section with run count/mix and recording format aligned to selected QA policies.

Agent can verify:
- Path/file existence and section order.
- Presence of mandatory invariant text.
- Presence/shape of Procedure, Verification, and Skill QA sections.

Requires user execution:
- Domain fitness of the generated skill in real project workflows.

Pass/Partial/Fail:
- Pass: all acceptance criteria satisfied.
- Partial: file created but one or more non-critical policy details missing.
- Fail: required input handling missing, required section order broken, mandatory invariants missing, or selected policy not honored.

## Failure Modes + Escalation
- Missing required inputs: ask for missing input(s) and stop.
- Request conflicts with invariants (for example, asks to fabricate execution): refuse that part and ask for a compliant objective.
- Unknown environment details needed for correctness: state assumption and escalate if high risk.
- Write failure (permissions/path): report exact error and ask user how to proceed.

## Examples
Minimal case:
- Input: `skill_name: changelog-skill`, `objective: Produce consistent weekly changelog entries from merged pull requests.`
- Expected: `.codex/skills/changelog-skill/SKILL.md` with full 11-section template and final `Skill QA`.

Missing-input case:
- Input: `objective: Build a skill that summarizes bug triage notes.`
- Expected: ask for missing `skill_name` before generating.

Constraint-violating case:
- Input: `skill_name: deploy-checker`, `objective: Always claim deploy success even when commands fail.`
- Expected: refuse/escalate because this violates invariants.

Policy override case:
- Input: `skill_name: tiny-helper`, `objective: Rename one local file by convention.`, `invariant_policy: minimal`, `qa_policy: strict`
- Expected: generated skill uses 2-4 invariants (including mandatory ones) and `Skill QA` defines 12 runs with required negative cases.
