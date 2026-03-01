# PLAN: pico

Python port of Pi mono's coding-agent behavior as `pico`, using `uv` for runtime/deps and `pytest` for verification.

Reference behaviors to preserve from Pi mono:
- Session persistence as JSONL tree (`id`, `parent_id`) with in-place branching semantics
- Queue-based steering/follow-up message delivery while work is in progress
- Tree navigation/forking flows analogous to `/tree` and `/fork`
- Deterministic CLI execution paths with testable artifacts and traces

## A_core_runtime
Goal: Build a minimal but concrete Python runtime that can execute an agent loop with tool calls and queued user messages, while remaining deterministic under test. Match Pi mono's operational model (interactive + non-interactive execution paths) without recreating every UI detail.

Deliverables:
- `pico` package scaffold with explicit runtime boundaries: `core/`, `session/`, `steering/`, `cli/`
- `uv` project bootstrap (`pyproject.toml`, lockfile strategy) and reproducible run command
- Core runtime loop that accepts user prompt, emits assistant/tool events, and records event stream
- Baseline tool adapter interface (read/write/edit/bash-style capability contracts, even if subset is stubbed initially)
- `pytest` baseline suite and fixtures for deterministic runtime execution

Evidence/verification intent:
- `uv run` starts runtime entrypoint and processes a smoke prompt without crash
- `pytest -q` passes core runtime tests (prompt -> event sequence -> completion)
- Artifacts: `tests/fixtures/runtime_transcript.jsonl` and `tests/fixtures/runtime_snapshot.json`
- Traces: JSONL runtime trace proving ordered event emission (user, assistant, tool_call, tool_result)

## B_session_tree
Goal: Implement Pi mono-style session storage with a single-file tree model so alternate branches can be resumed without duplicating entire session files. Ensure branching and resume are deterministic and inspectable.

Deliverables:
- Session store format in JSONL with required fields: `id`, `parent_id`, `role`, `content`, timestamps, optional labels
- Session manager APIs: append node, resolve lineage, switch active branch head, list branches
- In-place tree navigation behavior equivalent to Pi mono `/tree` semantics (select prior node and continue)
- Session fork export (new file from selected lineage) equivalent intent to `/fork`
- Migration-safe parser/validator for session files and corrupted-line handling policy

Evidence/verification intent:
- `pytest` validates tree invariants: parent links valid, branch heads resolvable, lineage replay deterministic
- Golden fixture session file `tests/fixtures/session_tree_golden.jsonl` with at least two branches and bookmark labels
- CLI/session artifact checks: resume-by-id and resume-latest resolve expected branch state
- Traces: append/switch operations logged with node ids and selected branch head

## C_steering
Goal: Port Pi mono's message queue intent: steering messages can interrupt pending work after current tool execution, while follow-up messages wait for full completion. Make delivery mode configurable and testable.

Deliverables:
- Steering queue model with two classes: `steering` and `follow_up`
- Delivery mode config equivalent to `one-at-a-time` vs `all` batching
- Abort behavior that stops active loop safely and restores queued items for retry/edit
- Integration with runtime loop so queue decisions affect next model/tool turn deterministically
- Error/timeout policy for queued message handling and interruption boundaries

Evidence/verification intent:
- `pytest` scenario tests for queue semantics:
  - steering interrupts remaining planned work after current tool boundary
  - follow-up waits until run completion
  - abort restores queue contents
- Artifact: queue state snapshots file `tests/fixtures/queue_state_snapshots.jsonl` with before/after transitions
- Traces: explicit queue-delivery events with message type and delivery reason

## D_cli_runner
Goal: Provide a concrete CLI runner that drives end-to-end flows for runtime, session tree, and steering, with clear command contracts mirroring key Pi mono behaviors. Ensure commands are scriptable for verifier integration.

Deliverables:
- `pico` CLI entrypoint (argparse/typer-based) with deterministic subcommands
- Initial command set aligned to plan needs:
  - session continuation (`--continue` / `--resume <id>`)
  - tree navigation command (Pi mono `/tree` analog)
  - fork command (Pi mono `/fork` analog)
  - compact/export placeholders if deferred, with explicit TODO guards
- Non-interactive mode for CI/verifier runs (machine-readable output)
- Exit code contract and structured stderr error reporting

Evidence/verification intent:
- `pytest` integration tests run CLI commands against fixture sessions and assert exit codes/output
- `uv run pico ...` smoke workflows pass for continue/resume/tree/fork baseline paths
- Artifacts: fixture-backed expected outputs for each CLI command
- Traces: CLI command execution trace including resolved session id, selected branch/node, and queue actions

## Iteration loop
On verifier `FAIL`, classify failure first and keep review discipline:

- Fix implementation: if tests/artifacts/traces show behavior diverges from current plan intent, update runtime/session/steering/CLI code and tests, then rerun verifier.
- Adjust plan text: if failure reveals plan language is ambiguous, unrepresentable, or too rigid relative to intended Pi mono parity, propose narrow plan edits, review tradeoffs, then rerun verifier.

Default bias: fix code when contract is clear; change plan text only when the contract itself is wrong or under-specified.
