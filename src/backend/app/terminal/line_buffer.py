"""Terminal line buffer parser and ANSI keystroke state machine."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class ParseEvent:
    """Discrete parsed keystroke event."""

    event_type: str  # "char", "enter", "backspace", "interrupt", "clear_line", "escape"
    raw: str  # raw bytes/string representation
    command: str | None = None  # extracted full command when event_type == "enter"


class LineBufferParser:
    """Reconstructs command line context from interactive raw character streams."""

    # Matches ANSI cursor movement and VT100 control sequences
    _ANSI_CSI_RE = re.compile(r"^\x1b\[([0-9;]*[a-zA-Z~])")

    def __init__(self) -> None:
        self._buffer: list[str] = []
        self._cursor: int = 0
        self._escape_buf: str = ""

    @property
    def current_line(self) -> str:
        """Current reconstructed command line text."""
        return "".join(self._buffer)

    @property
    def cursor_position(self) -> int:
        """Current zero-indexed cursor position in the line."""
        return self._cursor

    def clear(self) -> None:
        """Reset the buffer and cursor state."""
        self._buffer.clear()
        self._cursor = 0
        self._escape_buf = ""

    def feed(self, chunk: str) -> list[ParseEvent]:
        """Parse incoming raw character chunk and return list of discrete parse events."""
        events: list[ParseEvent] = []
        idx = 0
        n = len(chunk)

        while idx < n:
            # If currently in an escape sequence buffer
            if self._escape_buf:
                self._escape_buf += chunk[idx]
                idx += 1
                match = self._ANSI_CSI_RE.match(self._escape_buf)
                if match:
                    seq = match.group(0)
                    self._handle_csi_sequence(seq)
                    events.append(ParseEvent(event_type="escape", raw=self._escape_buf))
                    self._escape_buf = ""
                elif len(self._escape_buf) > 16 or not self._escape_buf.startswith("\x1b["):
                    # Abort runaway escape sequence
                    events.append(ParseEvent(event_type="escape", raw=self._escape_buf))
                    self._escape_buf = ""
                continue

            char = chunk[idx]

            # Detect start of escape sequence
            if char == "\x1b":
                self._escape_buf = "\x1b"
                idx += 1
                continue

            # Enter / Return (\r or \n)
            if char in ("\r", "\n"):
                # Handle CRLF pair: if \r followed by \n, advance past \n as well
                if char == "\r" and idx + 1 < n and chunk[idx + 1] == "\n":
                    idx += 1
                full_cmd = self.current_line.strip()
                events.append(ParseEvent(event_type="enter", raw=char, command=full_cmd))
                self.clear()
                idx += 1
                continue

            # Backspace / Delete (\x7f or \x08)
            if char in ("\x7f", "\x08"):
                if self._cursor > 0:
                    self._cursor -= 1
                    if self._cursor < len(self._buffer):
                        self._buffer.pop(self._cursor)
                events.append(ParseEvent(event_type="backspace", raw=char))
                idx += 1
                continue

            # Interrupt Ctrl+C (\x03)
            if char == "\x03":
                self.clear()
                events.append(ParseEvent(event_type="interrupt", raw=char))
                idx += 1
                continue

            # Clear line Ctrl+U (\x15)
            if char == "\x15":
                # Delete everything before cursor
                self._buffer = self._buffer[self._cursor :]
                self._cursor = 0
                events.append(ParseEvent(event_type="clear_line", raw=char))
                idx += 1
                continue

            # Tab completion / Tab key (\t)
            if char == "\t":
                events.append(ParseEvent(event_type="tab", raw=char))
                idx += 1
                continue

            # Other control characters (< 32, e.g. Ctrl+D \x04, Ctrl+Z \x1a, Bell \x07)
            if ord(char) < 32:
                events.append(ParseEvent(event_type="control", raw=char))
                idx += 1
                continue

            # Standard printable character (ASCII or Unicode)
            self._buffer.insert(self._cursor, char)
            self._cursor += 1
            events.append(ParseEvent(event_type="char", raw=char))
            idx += 1

        return events

    def _handle_csi_sequence(self, seq: str) -> None:
        """Process cursor navigation sequences to keep internal cursor synchronized."""
        # \x1b[C = Cursor Forward (Right)
        if seq.endswith("C"):
            self._cursor = min(len(self._buffer), self._cursor + 1)
        # \x1b[D = Cursor Backward (Left)
        elif seq.endswith("D"):
            self._cursor = max(0, self._cursor - 1)
        # \x1b[H or \x1b[1~ = Home
        elif seq.endswith("H") or seq == "\x1b[1~":
            self._cursor = 0
        # \x1b[F or \x1b[4~ = End
        elif seq.endswith("F") or seq == "\x1b[4~":
            self._cursor = len(self._buffer)
        # \x1b[3~ = Forward Delete
        elif seq == "\x1b[3~":
            if self._cursor < len(self._buffer):
                self._buffer.pop(self._cursor)
        # \x1b[A (Up) or \x1b[B (Down) - History recall
        elif seq.endswith(("A", "B")):
            # On history navigation, clear buffer to allow remote echo to re-populate if necessary
            self.clear()
