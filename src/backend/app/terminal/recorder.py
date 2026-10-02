"""Asciinema v2 (.cast) terminal session stream recorder."""

from __future__ import annotations

import hashlib
import json
import logging
import time
from pathlib import Path

logger = logging.getLogger(__name__)


class AsciinemaRecorder:
    """Streams terminal input/output into asciinema v2 JSONL (.cast) format."""

    def __init__(
        self,
        output_path: str | Path,
        width: int = 80,
        height: int = 24,
        title: str = "hzrukaze-terminal-audit",
    ) -> None:
        self.output_path = Path(output_path)
        self.width = width
        self.height = height
        self.title = title
        self._start_time: float | None = None
        self._file: any = None
        self._closed: bool = False

    def start(self) -> None:
        """Create target directories and write asciinema v2 header."""
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self._file = open(self.output_path, "w", encoding="utf-8")  # noqa: SIM115
        self._start_time = time.time()

        header = {
            "version": 2,
            "width": self.width,
            "height": self.height,
            "timestamp": int(self._start_time),
            "title": self.title,
            "env": {"TERM": "xterm-256color"},
        }
        self._file.write(json.dumps(header) + "\n")
        self._file.flush()

    def record_output(self, data: str) -> None:
        """Record a timestamped terminal output event."""
        self._write_event("o", data)

    def record_input(self, data: str) -> None:
        """Record a timestamped terminal input event."""
        self._write_event("i", data)

    def _write_event(self, event_type: str, data: str) -> None:
        if self._file is None or self._closed:
            return
        if not data:
            return

        now = time.time()
        start = self._start_time if self._start_time is not None else now
        elapsed = round(max(0.0, now - start), 6)

        event = [elapsed, event_type, data]
        try:
            self._file.write(json.dumps(event) + "\n")
            self._file.flush()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to record terminal event to %s: %s", self.output_path, exc)

    def close(self) -> str | None:
        """Close recording file and compute SHA-256 checksum."""
        if self._closed or self._file is None:
            return None

        try:
            self._file.close()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Error closing recording file: %s", exc)
        finally:
            self._closed = True

        if not self.output_path.exists():
            return None

        sha256 = hashlib.sha256()
        with open(self.output_path, "rb") as f:
            while chunk := f.read(65536):
                sha256.update(chunk)
        return sha256.hexdigest()
