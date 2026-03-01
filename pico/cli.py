"""Deterministic CLI entrypoint for session continuation, tree, and fork flows."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from pico.session import SessionTree


def _emit(payload: dict[str, Any], *, machine: bool) -> None:
    if machine:
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    else:
        print(payload.get("message", ""))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pico", description="pico CLI runner")
    parser.add_argument("--session", default="tests/fixtures/session_tree_golden.jsonl")
    parser.add_argument("--continue", dest="continue_session", action="store_true", help="continue latest session")
    parser.add_argument("--resume", dest="resume_id", default=None, help="resume from a session node id")
    parser.add_argument("--json", dest="machine", action="store_true", help="machine readable output")

    sub = parser.add_subparsers(dest="command")
    sub.add_parser("tree", help="print tree summary")

    fork_parser = sub.add_parser("fork", help="fork selected lineage")
    fork_parser.add_argument("node_id")
    fork_parser.add_argument("--output", required=True)

    # TODO(compact/export): implement compact and export command family.
    return parser


def _load_tree(path: str) -> SessionTree:
    return SessionTree(Path(path))


def run_cli(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        tree = _load_tree(args.session)

        if args.command == "tree":
            summary = tree.tree_summary()
            _emit({"command": "tree", "nodes": len(summary), "message": f"tree nodes={len(summary)}"}, machine=args.machine)
            return 0

        if args.command == "fork":
            out = tree.fork(args.node_id, Path(args.output))
            _emit({"command": "fork", "output": str(out), "message": f"forked -> {out}"}, machine=args.machine)
            return 0

        if args.resume_id:
            record = tree.resume(args.resume_id)
            _emit({"command": "resume", "id": record.id, "message": f"resumed {record.id}"}, machine=args.machine)
            return 0

        if args.continue_session:
            record = tree.resume(None)
            _emit({"command": "continue", "id": record.id, "message": f"continued {record.id}"}, machine=args.machine)
            return 0

        parser.print_help()
        return 0
    except Exception as exc:
        # structured stderr + explicit exit code contract for automation
        err = {"error": str(exc), "exit": 2}
        print(json.dumps(err, ensure_ascii=False) if args.machine else f"error: {exc}", file=sys.stderr)
        return 2


def main(argv: list[str] | None = None) -> int:
    return run_cli(argv)


if __name__ == "__main__":
    raise SystemExit(main())
