"""Simple trace logger for runtime diagnostics."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class TraceLogger:
    enabled: bool
    echo: bool = True
    filename: str = "agent_trace.log"

    def log(self, message: str) -> None:
        if not self.enabled:
            return

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{timestamp}] {message}"

        if self.echo:
            print(line)

        log_dir = Path.home() / ".fuanagent" / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / self.filename
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")
