#!/usr/bin/env python3
"""Minimal Obsidian-compatible YAML frontmatter subset parser (pure stdlib)."""

from __future__ import annotations

import re
from typing import Any

_YAML_KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*):(?:\s(.*)|)$")
_DOUBLE_ESCAPES: dict[str, str] = {
    '"': '"',
    "\\": "\\",
    "/": "/",
    "n": "\n",
    "r": "\r",
    "t": "\t",
}


def split_frontmatter(text: str) -> tuple[str | None, str, str | None]:
    """Split leading YAML frontmatter from body.

    Returns (fm_block, body, error). If no leading '---' exists, fm_block and
    error are both None. If opening '---' has no closing delimiter, error is set.
    """
    normalized = text.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, normalized, None

    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            return "\n".join(lines[1:idx]), "\n".join(lines[idx + 1 :]), None
    return None, normalized, "unclosed YAML frontmatter (missing closing ---)"


def _strip_unquoted_comment(text: str) -> str:
    """Strip trailing '# ...' comment on unquoted YAML text when preceded by whitespace."""
    for idx, ch in enumerate(text):
        if ch == "#" and (idx == 0 or text[idx - 1].isspace()):
            return text[:idx].rstrip()
    return text.rstrip()


def _parse_double_quoted(raw: str) -> tuple[str, int]:
    """Parse double-quoted YAML string starting at index 0; return (value, end_idx)."""
    chars: list[str] = []
    idx = 1
    length = len(raw)
    while idx < length:
        ch = raw[idx]
        if ch == "\\":
            idx += 1
            if idx >= length:
                raise ValueError("unterminated escape sequence in double-quoted string")
            esc = raw[idx]
            chars.append(_DOUBLE_ESCAPES.get(esc, esc))
            idx += 1
        elif ch == '"':
            return "".join(chars), idx + 1
        else:
            chars.append(ch)
            idx += 1
    raise ValueError("unclosed double-quoted string")


def _parse_single_quoted(raw: str) -> tuple[str, int]:
    """Parse single-quoted YAML string starting at index 0; return (value, end_idx)."""
    chars: list[str] = []
    idx = 1
    length = len(raw)
    while idx < length:
        ch = raw[idx]
        if ch == "'":
            if idx + 1 < length and raw[idx + 1] == "'":
                chars.append("'")
                idx += 2
            else:
                return "".join(chars), idx + 1
        else:
            chars.append(ch)
            idx += 1
    raise ValueError("unclosed single-quoted string")


def _parse_scalar(raw: str) -> Any:
    """Parse a YAML scalar (distinguishing quoted strings from bool/null)."""
    value = raw.strip()
    if not value:
        return None
    if value[0] in ('"', "'"):
        parser = _parse_double_quoted if value[0] == '"' else _parse_single_quoted
        parsed, end = parser(value)
        trailing = _strip_unquoted_comment(value[end:].strip())
        if trailing:
            raise ValueError(f"unexpected trailing characters after quoted string: {trailing!r}")
        return parsed

    clean = _strip_unquoted_comment(value).strip()
    if clean == "":
        return None
    low = clean.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "~"):
        return None
    return clean


def _parse_flow_list(raw: str, pos: int = 0) -> tuple[list[Any], int]:
    """Parse a YAML inline flow list '[...]' starting at pos."""
    if pos >= len(raw) or raw[pos] != "[":
        raise ValueError("expected '[' to start inline list")
    items: list[Any] = []
    pos += 1
    length = len(raw)

    while pos < length:
        while pos < length and raw[pos].isspace():
            pos += 1
        if pos >= length:
            raise ValueError("unclosed inline list '['")
        if raw[pos] == "]":
            return items, pos + 1

        if raw[pos] == "[":
            sub_list, pos = _parse_flow_list(raw, pos)
            items.append(sub_list)
        elif raw[pos] == '"':
            val, consumed = _parse_double_quoted(raw[pos:])
            items.append(val)
            pos += consumed
        elif raw[pos] == "'":
            val, consumed = _parse_single_quoted(raw[pos:])
            items.append(val)
            pos += consumed
        else:
            start = pos
            while pos < length and raw[pos] not in (",", "]"):
                pos += 1
            items.append(_parse_scalar(raw[start:pos].strip()))

        while pos < length and raw[pos].isspace():
            pos += 1
        if pos < length and raw[pos] == ",":
            pos += 1
            continue
        if pos < length and raw[pos] == "]":
            return items, pos + 1
        raise ValueError(f"expected ',' or ']' in inline list near {raw[pos:pos + 12]!r}")

    raise ValueError("unclosed inline list '['")


def _parse_inline_value(raw: str) -> Any:
    """Parse an inline YAML value (inline list or scalar)."""
    stripped = raw.strip()
    if not stripped:
        return None
    if stripped[0] == "[":
        items, end = _parse_flow_list(stripped, 0)
        trailing = _strip_unquoted_comment(stripped[end:].strip())
        if trailing:
            raise ValueError(f"unexpected trailing characters after inline list: {trailing!r}")
        return items
    return _parse_scalar(stripped)


def _consume_block_scalar(lines: list[str], start: int, indicator: str) -> tuple[str, int]:
    """Consume a '|' or '>' indented block scalar starting at line index `start`."""
    style = indicator[0]
    block_lines: list[str] = []
    idx = start
    base_indent: int | None = None
    while idx < len(lines):
        sub = lines[idx]
        if not sub.strip():
            block_lines.append("")
            idx += 1
            continue
        indent = len(sub) - len(sub.lstrip(" "))
        if indent == 0:
            break
        if base_indent is None:
            base_indent = indent
        block_lines.append(sub[min(indent, base_indent) :])
        idx += 1
    joined = "\n".join(block_lines) if style == "|" else " ".join(s.strip() for s in block_lines)
    return (joined.strip() if indicator.endswith("-") else joined), idx


def _consume_block_list(
    lines: list[str], start: int, key: str, errors: list[str]
) -> tuple[list[Any] | None, int]:
    """Consume indented '- item' lines; returns (list_or_none, next_idx)."""
    idx = start
    items: list[Any] = []
    found = False
    while idx < len(lines):
        sub = lines[idx]
        stripped = sub.strip()
        if not stripped or stripped.startswith("#"):
            idx += 1
            continue
        if _YAML_KEY_RE.match(sub):
            break
        if stripped == "-" or stripped.startswith("- "):
            found = True
            try:
                items.append(_parse_inline_value(stripped[1:].strip()))
            except ValueError as exc:
                errors.append(f"line {idx + 1} ({key}): {exc}")
            idx += 1
        else:
            errors.append(f"line {idx + 1} ({key}): unsupported nested YAML line {sub!r}")
            idx += 1
    return (items if found else None), idx


def parse_yaml_frontmatter(block: str) -> tuple[dict[str, Any], list[str]]:
    """Parse a YAML frontmatter block into (data_dict, error_list)."""
    data: dict[str, Any] = {}
    errors: list[str] = []
    lines = block.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    idx = 0

    while idx < len(lines):
        line = lines[idx]
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            idx += 1
            continue

        match = _YAML_KEY_RE.match(line)
        if not match:
            errors.append(f"line {idx + 1}: unexpected frontmatter line {line!r}")
            idx += 1
            continue

        key = match.group(1)
        rest = (match.group(2) or "").strip()
        if key in data:
            errors.append(f"line {idx + 1}: duplicate key {key!r}")

        if rest in ("|", "|-", "|+", ">", ">-", ">+"):
            data[key], idx = _consume_block_scalar(lines, idx + 1, rest)
            continue

        effective = (
            _strip_unquoted_comment(rest) if rest and rest[0] not in ('"', "'", "[") else rest
        )
        if effective:
            try:
                data[key] = _parse_inline_value(rest)
            except ValueError as exc:
                errors.append(f"line {idx + 1} ({key}): {exc}")
                data[key] = None
            idx += 1
            continue

        data[key], idx = _consume_block_list(lines, idx + 1, key, errors)

    return data, errors
