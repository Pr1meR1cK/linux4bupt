"""Clean terminal output from script command recordings.

Strips control characters: ^D (0x04), backspace (0x08), and bare ANSI escape sequences.
"""

import re


def clean_terminal_output(raw_lines: list) -> list:
    """Remove control characters and ANSI sequences from terminal output lines.

    Args:
        raw_lines: list of raw string lines from script recording

    Returns:
        list of cleaned string lines
    """
    cleaned = []
    for line in raw_lines:
        # Remove control chars except tab, newline, carriage return
        line = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', line)
        # Remove bare ANSI escape sequences (\x1b[...m)
        line = re.sub(r'\x1b\[[0-9;]*[a-zA-Z]', '', line)
        # Normalize trailing whitespace
        line = line.rstrip('\r\n')
        cleaned.append(line)
    return cleaned


def clean_terminal_text(raw_text: str) -> str:
    """Clean a single string of terminal output."""
    lines = raw_text.split('\n')
    cleaned_lines = clean_terminal_output(lines)
    return '\n'.join(cleaned_lines)
