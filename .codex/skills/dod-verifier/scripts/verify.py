#!/usr/bin/env python3
"""Standalone DoD stage verifier.

Exit codes:
- 0: PASS
- 1: FAIL
- 2: runtime/configuration error (also treated as FAIL by callers)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import jsonschema
import yaml

DEFAULT_SCHEMA = Path(".codex/skills/dod-spec-writer/schema/dod.schema.json")


@dataclass
class CheckResult:
    ok: bool
    messages: list[str]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Verify a DoD stage deterministically")
    parser.add_argument("--dod", required=True, help="Path to DOD.yaml")
    parser.add_argument("--stage", required=True, help="Stage ID to verify")
    parser.add_argument("--schema", default=None, help="Optional schema path override")
    parser.add_argument(
        "--trace",
        default=None,
        help="Optional trace file override (applies to codex_jsonl/agent_jsonl sources)",
    )
    return parser.parse_args()


def resolve_path(raw: str, base: Path) -> Path:
    p = Path(raw)
    return p if p.is_absolute() else (base / p).resolve()


def read_yaml(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def validate_schema(dod_doc: dict[str, Any], schema_path: Path) -> list[str]:
    try:
        schema_doc = read_json(schema_path)
    except Exception as exc:
        return [f"schema unreadable: {schema_path}: {exc}"]

    validator = jsonschema.Draft202012Validator(schema_doc)
    errors = sorted(validator.iter_errors(dod_doc), key=lambda e: list(e.absolute_path))
    out = []
    for err in errors:
        loc = "/".join(str(x) for x in err.absolute_path) or "<root>"
        out.append(f"schema error at {loc}: {err.message}")
    return out


def load_trace_events(trace_path: Path) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    with trace_path.open("r", encoding="utf-8") as f:
        for i, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid jsonl at line {i}: {exc}") from exc
            if not isinstance(obj, dict):
                raise ValueError(f"invalid jsonl at line {i}: expected object")
            events.append(obj)
    return events


def trace_path_for(
    source: str | None,
    defaults: dict[str, Any],
    cwd: Path,
    trace_override: str | None,
    op_name: str,
) -> tuple[Path | None, str | None]:
    trace_defaults = (defaults or {}).get("trace") or {}
    raw_trace = trace_override or trace_defaults.get(source)
    if not raw_trace:
        return None, f"{op_name} missing trace path for source={source}"

    trace_path = resolve_path(raw_trace, cwd)
    if not trace_path.exists():
        return None, f"{op_name} missing trace file: {trace_path}"
    return trace_path, None


def check_files_exist(check: dict[str, Any], cwd: Path) -> CheckResult:
    missing = [str(resolve_path(p, cwd)) for p in check.get("paths", []) if not resolve_path(p, cwd).exists()]
    if missing:
        return CheckResult(False, [f"files_exist missing: {m}" for m in missing])
    return CheckResult(True, ["files_exist: ok"])


def check_file_contains_regex(check: dict[str, Any], cwd: Path) -> CheckResult:
    path = resolve_path(check.get("path", ""), cwd)
    if not path.exists():
        return CheckResult(False, [f"file_contains_regex missing file: {path}"])

    try:
        text = path.read_text(encoding="utf-8")
    except Exception as exc:
        return CheckResult(False, [f"file_contains_regex read failed: {path}: {exc}"])

    misses = [pat for pat in check.get("patterns", []) if re.search(pat, text, flags=re.MULTILINE) is None]
    if misses:
        return CheckResult(False, [f"file_contains_regex no match: {path}: /{pat}/" for pat in misses])
    return CheckResult(True, ["file_contains_regex: ok"])


def check_command_succeeds(check: dict[str, Any], cwd: Path, default_timeout_seconds: int) -> CheckResult:
    cmd = check.get("cmd", "")
    run_cwd = resolve_path(check.get("cwd", str(cwd)), cwd)
    timeout = int(check.get("timeout_seconds") or default_timeout_seconds)
    extra_env = {str(k): str(v) for k, v in (check.get("env") or {}).items()}
    env = os.environ.copy()
    env.update(extra_env)

    try:
        proc = subprocess.run(
            cmd,
            shell=True,
            cwd=run_cwd,
            env=env,
            timeout=timeout,
            capture_output=True,
            text=True,
        )
    except Exception as exc:
        return CheckResult(False, [f"command_succeeds execution error: {exc}"])

    if proc.returncode == 0:
        return CheckResult(True, [f"command_succeeds: ok: {cmd}"])

    msgs = [f"command_succeeds non-zero ({proc.returncode}): {cmd}"]
    if proc.stdout:
        msgs.append(f"stdout: {proc.stdout.strip()}")
    if proc.stderr:
        msgs.append(f"stderr: {proc.stderr.strip()}")
    return CheckResult(False, msgs)


def check_trace_invariants(
    check: dict[str, Any], defaults: dict[str, Any], cwd: Path, trace_override: str | None
) -> CheckResult:
    trace_path, err = trace_path_for(check.get("source"), defaults, cwd, trace_override, "trace_invariants")
    if err:
        return CheckResult(False, [err])

    try:
        lines = trace_path.read_text(encoding="utf-8").splitlines()
    except Exception as exc:
        return CheckResult(False, [f"trace_invariants read failed: {trace_path}: {exc}"])

    misses = [rule for rule in check.get("rules", []) if not any(re.search(rule, line) for line in lines)]
    if misses:
        return CheckResult(False, [f"trace_invariants unmet rule: /{rule}/ in {trace_path}" for rule in misses])
    return CheckResult(True, ["trace_invariants: ok"])


def check_trace_contains_any(
    check: dict[str, Any], defaults: dict[str, Any], cwd: Path, trace_override: str | None
) -> CheckResult:
    trace_path, err = trace_path_for(check.get("source"), defaults, cwd, trace_override, "trace_contains_any")
    if err:
        return CheckResult(False, [err])

    try:
        events = load_trace_events(trace_path)
    except Exception as exc:
        return CheckResult(False, [f"trace_contains_any parse failed: {trace_path}: {exc}"])

    for spec in check.get("any", []):
        event_type = spec.get("event_type")
        tool_name = spec.get("tool_name")
        regex = spec.get("regex")
        for ev in events:
            if event_type and str(ev.get("event_type")) != str(event_type):
                continue
            if tool_name and str(ev.get("tool_name")) != str(tool_name):
                continue
            if regex and re.search(regex, json.dumps(ev, ensure_ascii=False, sort_keys=True)):
                return CheckResult(True, ["trace_contains_any: ok"])

    return CheckResult(False, [f"trace_contains_any no event matched in {trace_path}"])


def evaluate_check(
    check: dict[str, Any],
    section: str,
    defaults: dict[str, Any],
    cwd: Path,
    trace_override: str | None,
) -> CheckResult:
    op = check.get("op")
    timeout_default = int(((defaults or {}).get("timeouts") or {}).get("command_seconds") or 60)

    if op == "files_exist":
        return check_files_exist(check, cwd)
    if op == "file_contains_regex":
        return check_file_contains_regex(check, cwd)
    if op == "command_succeeds":
        return check_command_succeeds(check, cwd, timeout_default)
    if op == "trace_invariants":
        return check_trace_invariants(check, defaults, cwd, trace_override)
    if op == "trace_contains_any":
        return check_trace_contains_any(check, defaults, cwd, trace_override)
    if op == "note":
        return CheckResult(True, [f"note: {check.get('text', '')}"])
    if op == "any_of":
        messages: list[str] = []
        for sub in check.get("checks", []):
            sub_result = evaluate_check(sub, section, defaults, cwd, trace_override)
            messages.extend(sub_result.messages)
            if sub_result.ok:
                return CheckResult(True, ["any_of: ok", *messages])
        return CheckResult(False, ["any_of: none matched", *messages])

    if op in {"plugin", "scenario"}:
        msg = f"{op} unsupported by standalone verifier"
        if section == "must":
            return CheckResult(False, [msg])
        prefix = "WARN" if section == "should" else "SKIP"
        return CheckResult(True, [f"{prefix}: {msg}"])

    if section == "must":
        return CheckResult(False, [f"unknown op in must: {op}"])
    if section == "should":
        return CheckResult(True, [f"WARN: unknown op in should: {op}"])
    return CheckResult(True, [f"SKIP: unknown op in advisory: {op}"])


def verify_stage(doc: dict[str, Any], stage_id: str, cwd: Path, trace_override: str | None) -> tuple[bool, list[str]]:
    stage = (doc.get("stages") or {}).get(stage_id)
    if not isinstance(stage, dict):
        return False, [f"stage not found: {stage_id}"]

    defaults = doc.get("defaults") or {}
    messages: list[str] = []

    for section in ("must", "should", "advisory"):
        for i, chk in enumerate(stage.get(section) or [], start=1):
            res = evaluate_check(chk, section, defaults, cwd, trace_override)
            messages.extend([f"{section}[{i}] {m}" for m in res.messages])
            if section == "must" and not res.ok:
                return False, messages

    return True, messages


def resolve_schema_path(args: argparse.Namespace, doc: dict[str, Any], cwd: Path) -> Path:
    if args.schema:
        return resolve_path(args.schema, cwd)

    schema_ref = doc.get("schema_ref")
    if isinstance(schema_ref, str) and schema_ref.strip():
        return resolve_path(schema_ref, cwd)

    return resolve_path(str(DEFAULT_SCHEMA), cwd)


def main() -> int:
    args = parse_args()
    cwd = Path.cwd()
    dod_path = resolve_path(args.dod, cwd)
    if not dod_path.exists():
        print(f"FAIL: dod missing: {dod_path}")
        return 1

    try:
        doc = read_yaml(dod_path)
    except Exception as exc:
        print(f"FAIL: dod unreadable: {dod_path}: {exc}")
        return 1

    if not isinstance(doc, dict):
        print("FAIL: dod document must be a mapping")
        return 1

    schema_path = resolve_schema_path(args, doc, cwd)
    if not schema_path.exists():
        print(f"FAIL: schema missing: {schema_path}")
        return 1

    schema_errors = validate_schema(doc, schema_path)
    if schema_errors:
        print("FAIL: schema validation")
        for line in schema_errors:
            print(f"- {line}")
        return 1

    ok, details = verify_stage(doc, args.stage, cwd, args.trace)
    print("PASS" if ok else "FAIL")
    for line in details:
        print(f"- {line}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
