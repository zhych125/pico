"""Session tree operations: lineage, branch navigation, resume, and fork."""

from __future__ import annotations

from pathlib import Path

from .store import SessionRecord, append_record, load_records


class SessionTree:
    def __init__(self, path: Path) -> None:
        self.path = path

    def append(
        self,
        *,
        id: str,
        parent_id: str | None,
        role: str,
        content: str,
        label: str | None = None,
    ) -> SessionRecord:
        record = SessionRecord.new(
            id=id,
            parent_id=parent_id,
            role=role,
            content=content,
            label=label,
        )
        append_record(self.path, record)
        return record

    def records(self) -> list[SessionRecord]:
        records, _ = load_records(self.path)
        return records

    def by_id(self) -> dict[str, SessionRecord]:
        return {record.id: record for record in self.records()}

    def lineage(self, node_id: str) -> list[SessionRecord]:
        all_nodes = self.by_id()
        if node_id not in all_nodes:
            raise KeyError(f"unknown node id: {node_id}")

        out: list[SessionRecord] = []
        current = all_nodes[node_id]
        while True:
            out.append(current)
            if current.parent_id is None:
                break
            current = all_nodes[current.parent_id]
        out.reverse()
        return out

    def branch_heads(self) -> list[str]:
        records = self.records()
        parent_ids = {record.parent_id for record in records if record.parent_id}
        heads = [record.id for record in records if record.id not in parent_ids]
        return sorted(heads)

    def resume(self, node_id: str | None = None) -> SessionRecord:
        records = self.records()
        if not records:
            raise ValueError("cannot resume empty tree")
        if node_id is None:
            return records[-1]
        mapping = self.by_id()
        if node_id not in mapping:
            raise KeyError(f"unknown resume id: {node_id}")
        return mapping[node_id]

    def tree_summary(self) -> list[dict[str, str | None]]:
        return [
            {
                "id": record.id,
                "parent_id": record.parent_id,
                "label": record.label,
                "role": record.role,
            }
            for record in self.records()
        ]

    def fork(self, node_id: str, export_path: Path) -> Path:
        lineage = self.lineage(node_id)
        export_path.parent.mkdir(parents=True, exist_ok=True)
        if export_path.exists():
            export_path.unlink()
        for record in lineage:
            append_record(export_path, record)
        return export_path
