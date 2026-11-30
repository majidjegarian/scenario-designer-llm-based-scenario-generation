"""Per-user JSON log of every request and generated scenario set."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path


def safe_name(user_name: str) -> str:
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in user_name) or "anonymous"


class ChatLog:
    def __init__(self, directory: str | Path = "chat_logs"):
        self.directory = Path(directory)

    def path_for(self, user_name: str) -> Path:
        return self.directory / f"{safe_name(user_name)}_chat_log.json"

    def save(self, user_name: str, settings: dict, payload: dict, response: str) -> Path:
        """Append one interaction: the UI settings, the payload sent to the designer and its output."""
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.path_for(user_name)
        now = datetime.now().isoformat()
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
        else:
            data = {"user_name": user_name, "created_at": now, "interactions": []}
        data["interactions"].append(
            {"timestamp": now, "user_settings": settings, "payload": payload, "ai_response": response}
        )
        data["last_updated"] = now
        data["total_interactions"] = len(data["interactions"])
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)
        return path
