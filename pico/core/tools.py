"""Sandboxed tools for file and command operations."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

PICO_WORKSPACE_ROOT = Path(os.environ.get("PICO_WORKSPACE_ROOT", Path.cwd())).resolve()


class ToolRejectedError(ValueError):
    """Raised when a tool attempts to escape the workspace jail."""


def resolve(path: str | Path) -> Path:
    """Resolve a user path inside the workspace root or reject it."""
    candidate = Path(path)
    full = (PICO_WORKSPACE_ROOT / candidate).resolve() if not candidate.is_absolute() else candidate.resolve()
    try:
        full.relative_to(PICO_WORKSPACE_ROOT)
    except ValueError as exc:
        raise ToolRejectedError(f"reject path outside workspace: {path}") from exc
    return full


def read_file(path: str | Path) -> str:
    return resolve(path).read_text(encoding="utf-8")


def write_file(path: str | Path, content: str) -> None:
    target = resolve(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def apply_patch(path: str | Path, old: str, new: str) -> str:
    target = resolve(path)
    text = target.read_text(encoding="utf-8")
    if old not in text:
        raise ToolRejectedError("reject patch because old text is missing")
    updated = text.replace(old, new, 1)
    target.write_text(updated, encoding="utf-8")
    return updated


def run_command(command: str, cwd: str | Path = ".") -> subprocess.CompletedProcess[str]:
    run_cwd = resolve(cwd)
    return subprocess.run(
        command,
        cwd=run_cwd,
        shell=True,
        check=False,
        capture_output=True,
        text=True,
    )
