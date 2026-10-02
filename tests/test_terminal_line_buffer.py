"""Unit tests for Terminal LineBufferParser."""

from __future__ import annotations

from app.terminal.line_buffer import LineBufferParser


def test_line_buffer_simple_typing_and_enter():
    parser = LineBufferParser()
    events = parser.feed("ls -la\r")

    assert len(events) == 7
    char_events = [e for e in events if e.event_type == "char"]
    assert len(char_events) == 6
    enter_events = [e for e in events if e.event_type == "enter"]
    assert len(enter_events) == 1
    assert enter_events[0].command == "ls -la"
    assert parser.current_line == ""  # Reset after Enter


def test_line_buffer_backspace_correction():
    parser = LineBufferParser()
    # Type "systemctl restart nginxx", backspace once, append "x", Enter
    parser.feed("systemctl restart nginxx")
    assert parser.current_line == "systemctl restart nginxx"

    events_bs = parser.feed("\x7f")  # Backspace
    assert len(events_bs) == 1
    assert events_bs[0].event_type == "backspace"
    assert parser.current_line == "systemctl restart nginx"

    events_enter = parser.feed("\r")
    assert events_enter[0].command == "systemctl restart nginx"


def test_line_buffer_multiple_backspaces_at_boundary():
    parser = LineBufferParser()
    parser.feed("abc")
    parser.feed("\x7f\x7f\x7f\x7f\x7f")  # 5 backspaces on 3 characters
    assert parser.current_line == ""
    assert parser.cursor_position == 0

    events = parser.feed("pwd\n")
    assert events[-1].command == "pwd"


def test_line_buffer_ctrl_c_interrupt():
    parser = LineBufferParser()
    parser.feed("rm -rf /some/dir")
    assert parser.current_line == "rm -rf /some/dir"

    events = parser.feed("\x03")  # Ctrl+C
    assert len(events) == 1
    assert events[0].event_type == "interrupt"
    assert parser.current_line == ""
    assert parser.cursor_position == 0


def test_line_buffer_ctrl_u_clear_line():
    parser = LineBufferParser()
    parser.feed("curl -X POST https://example.com")
    events = parser.feed("\x15")  # Ctrl+U
    assert len(events) == 1
    assert events[0].event_type == "clear_line"
    assert parser.current_line == ""


def test_line_buffer_cursor_navigation_and_insert():
    parser = LineBufferParser()
    # Type "ac"
    parser.feed("ac")
    assert parser.current_line == "ac"
    assert parser.cursor_position == 2

    # Left arrow: \x1b[D
    parser.feed("\x1b[D")
    assert parser.cursor_position == 1

    # Insert "b" -> becomes "abc"
    parser.feed("b")
    assert parser.current_line == "abc"
    assert parser.cursor_position == 2

    # Right arrow: \x1b[C -> position 3
    parser.feed("\x1b[C")
    assert parser.cursor_position == 3

    # Home key: \x1b[H -> position 0
    parser.feed("\x1b[H")
    assert parser.cursor_position == 0

    # Insert "start-"
    parser.feed("start-")
    assert parser.current_line == "start-abc"

    # End key: \x1b[F -> position 9
    parser.feed("\x1b[F")
    assert parser.cursor_position == len("start-abc")


def test_line_buffer_crlf_pair():
    parser = LineBufferParser()
    events = parser.feed("whoami\r\n")
    enter_events = [e for e in events if e.event_type == "enter"]
    assert len(enter_events) == 1
    assert enter_events[0].command == "whoami"


def test_line_buffer_multiline_pasted_chunk():
    parser = LineBufferParser()
    pasted = "uptime\r\nuname -a\r\n"
    events = parser.feed(pasted)

    enter_events = [e for e in events if e.event_type == "enter"]
    assert len(enter_events) == 2
    assert enter_events[0].command == "uptime"
    assert enter_events[1].command == "uname -a"
