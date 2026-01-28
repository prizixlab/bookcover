from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from .images import ensure_dir
from .models import ExportPayload, SessionHistoryRecord


def timestamp_now() -> str:
    return datetime.utcnow().strftime("%Y%m%d_%H%M%S")


def slugify(text: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "-" for ch in text).strip("-")


def export_payload(base_dir: Path, payload: ExportPayload) -> Path:
    output_dir = base_dir / payload.book_slug / payload.timestamp
    ensure_dir(output_dir)

    metadata_path = output_dir / "metadata.json"
    with metadata_path.open("w", encoding="utf-8") as handle:
        json.dump(payload.model_dump(mode="json"), handle, indent=2)

    return output_dir


def append_session_history(base_dir: Path, record: SessionHistoryRecord) -> Path:
    ensure_dir(base_dir)
    history_path = base_dir / "session_history.jsonl"
    with history_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record.model_dump(mode="json")) + "\n")
    return history_path


def build_metadata_payload(data: dict[str, Any]) -> dict[str, Any]:
    return data
