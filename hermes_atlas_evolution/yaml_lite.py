"""Minimal, safe, pure-stdlib YAML subset reader for standalone runs without PyYAML.

Hermes' own Python always carries PyYAML, and the plugin uses `yaml.safe_load` whenever available. When an operator
runs `python3 -m hermes_atlas_evolution` or `install.sh` under a bare system Python without PyYAML, this parser reads
Hermes' `config.yaml` and `plugin.yaml` cleanly (mappings, sequences, flow `{...}` / `[...]`, quoted and block strings,
numbers, booleans, nulls, and `#` comments) without executing tags, anchors, or arbitrary objects. Any construct outside
this safe subset raises `ValueError`, which callers treat identically to an unreadable file (`config_unread` fail-closed).
"""

from __future__ import annotations

import re

MAX_BYTES = 2 * 1024 * 1024
MAX_DEPTH = 32
_INT = re.compile(r"^[+-]?(?:0|[1-9][0-9_]*)$")
_FLOAT = re.compile(r"^[+-]?(?:[0-9][0-9_]*\.[0-9_]*(?:[eE][+-]?[0-9]+)?|\.[0-9_]+(?:[eE][+-]?[0-9]+)?|[0-9][0-9_]*[eE][+-]?[0-9]+)$")
_ESCAPE = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\", '"': '"', "/": "/", "0": "\0", "b": "\b", "f": "\f"}


class YAMLError(ValueError):
    """Raised when input exceeds bounds or uses YAML features outside the safe subset."""


def _strip_comment(line: str) -> str:
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(line):
        if escaped:
            escaped = False
            continue
        if in_double:
            if ch == "\\":
                escaped = True
            elif ch == '"':
                in_double = False
        elif in_single:
            if ch == "'":
                in_single = False
        else:
            if ch == '"':
                in_double = True
            elif ch == "'":
                in_single = True
            elif ch == "#" and (idx == 0 or line[idx - 1].isspace()):
                return line[:idx].rstrip()
    if in_single or in_double:
        raise YAMLError("unterminated quote")
    return line.rstrip()


def _unquote_double(raw: str) -> str:
    out = []
    idx = 1
    end = len(raw) - 1
    while idx < end:
        ch = raw[idx]
        if ch == "\\":
            idx += 1
            if idx >= end:
                raise YAMLError("incomplete escape")
            esc = raw[idx]
            if esc in _ESCAPE:
                out.append(_ESCAPE[esc])
            elif esc == "u" and idx + 4 < len(raw) - 1:
                out.append(chr(int(raw[idx + 1:idx + 5], 16)))
                idx += 4
            elif esc == "x" and idx + 2 < len(raw) - 1:
                out.append(chr(int(raw[idx + 1:idx + 3], 16)))
                idx += 2
            else:
                out.append(esc)
        else:
            out.append(ch)
        idx += 1
    return "".join(out)


def _split_top(text: str, sep: str) -> list[str]:
    parts = []
    start = 0
    depth = 0
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(text):
        if escaped:
            escaped = False
            continue
        if in_double:
            if ch == "\\":
                escaped = True
            elif ch == '"':
                in_double = False
        elif in_single:
            if ch == "'":
                in_single = False
        else:
            if ch == '"':
                in_double = True
            elif ch == "'":
                in_single = True
            elif ch in "[{":
                depth += 1
            elif ch in "]}":
                depth -= 1
                if depth < 0:
                    raise YAMLError("unbalanced bracket")
            elif ch == sep and depth == 0:
                parts.append(text[start:idx])
                start = idx + 1
    if depth != 0 or in_single or in_double:
        raise YAMLError("unbalanced flow collection")
    parts.append(text[start:])
    return parts


def _split_key_value(text: str) -> tuple[str, str] | None:
    depth = 0
    in_single = False
    in_double = False
    escaped = False
    for idx, ch in enumerate(text):
        if escaped:
            escaped = False
            continue
        if in_double:
            if ch == "\\":
                escaped = True
            elif ch == '"':
                in_double = False
        elif in_single:
            if ch == "'":
                in_single = False
        else:
            if ch == '"':
                in_double = True
            elif ch == "'":
                in_single = True
            elif ch in "[{":
                depth += 1
            elif ch in "]}":
                depth -= 1
            elif ch == ":" and depth == 0 and (idx + 1 == len(text) or text[idx + 1].isspace()):
                return text[:idx].strip(), text[idx + 1:].strip()
    return None


def _parse_key(raw: str) -> str:
    raw = raw.strip()
    if not raw:
        raise YAMLError("empty mapping key")
    if len(raw) >= 2 and raw[0] == '"' and raw[-1] == '"':
        return _unquote_double(raw)
    if len(raw) >= 2 and raw[0] == "'" and raw[-1] == "'":
        return raw[1:-1].replace("''", "'")
    if raw.startswith(("!", "&", "*", "<<")):
        raise YAMLError("unsupported YAML tag or anchor")
    return raw


def _parse_scalar(raw: str, depth: int):
    if depth > MAX_DEPTH:
        raise YAMLError("maximum nesting depth exceeded")
    raw = raw.strip()
    if raw == "" or raw in ("null", "Null", "NULL", "~"):
        return None
    if raw in ("true", "True", "TRUE"):
        return True
    if raw in ("false", "False", "FALSE"):
        return False
    if raw.startswith(("!", "&", "*")):
        raise YAMLError("unsupported YAML tag or anchor")
    if len(raw) >= 2 and raw[0] == '"' and raw[-1] == '"':
        return _unquote_double(raw)
    if len(raw) >= 2 and raw[0] == "'" and raw[-1] == "'":
        return raw[1:-1].replace("''", "'")
    if raw[0] == "[" and raw[-1] == "]":
        inner = raw[1:-1].strip()
        if not inner:
            return []
        items = _split_top(inner, ",")
        if items and items[-1].strip() == "":
            items.pop()
        return [_parse_scalar(item, depth + 1) for item in items]
    if raw[0] == "{" and raw[-1] == "}":
        inner = raw[1:-1].strip()
        if not inner:
            return {}
        out = {}
        entries = _split_top(inner, ",")
        if entries and entries[-1].strip() == "":
            entries.pop()
        for entry in entries:
            kv = _split_key_value(entry.strip())
            if kv is None:
                raise YAMLError("invalid flow mapping entry")
            out[_parse_key(kv[0])] = _parse_scalar(kv[1], depth + 1)
        return out
    if raw[0] in "[{":
        raise YAMLError("unterminated flow collection")
    if _INT.fullmatch(raw):
        return int(raw.replace("_", ""))
    if _FLOAT.fullmatch(raw):
        return float(raw.replace("_", ""))
    return raw


def _prepare_lines(text: str) -> list[tuple[int, str, str]]:
    """Return [(indent, stripped_without_comment, raw_after_indent)] for non-empty lines."""
    rows = []
    for raw_line in text.splitlines():
        if "\t" in raw_line[:len(raw_line) - len(raw_line.lstrip(" \t"))]:
            raise YAMLError("tabs in YAML indentation")
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        body = raw_line[indent:]
        if not body or body.lstrip().startswith("#"):
            continue
        rows.append((indent, body))
    return rows


def _parse_block_scalar(lines: list[tuple[int, str]], index: int, parent_indent: int, style: str) -> tuple[str, int]:
    header = lines[index - 1][1] if index > 0 else ""
    _ = header
    chomp = "clip"
    if len(style) > 1:
        mod = style[1:]
        if mod == "-":
            chomp = "strip"
        elif mod == "+":
            chomp = "keep"
        elif not mod.isdigit():
            raise YAMLError("unsupported block scalar header")
    collected: list[str] = []
    block_indent: int | None = None
    pos = index
    while pos < len(lines):
        indent, body = lines[pos]
        if indent <= parent_indent:
            break
        if block_indent is None:
            block_indent = indent
        pad = " " * max(0, indent - block_indent)
        collected.append(pad + body.rstrip("\r"))
        pos += 1
    if style.startswith(">"):
        text = " ".join(part.strip() for part in collected if part.strip())
    else:
        text = "\n".join(collected)
    if chomp == "clip" and text:
        text += "\n"
    elif chomp == "keep":
        text += "\n"
    return text, pos


def _parse_node(lines: list[tuple[int, str]], index: int, indent: int, depth: int):
    if depth > MAX_DEPTH:
        raise YAMLError("maximum nesting depth exceeded")
    if index >= len(lines):
        return None, index
    cur_indent, raw_body = lines[index]
    if cur_indent < indent:
        return None, index
    clean = _strip_comment(raw_body)
    if clean.startswith("- ") or clean == "-":
        return _parse_seq(lines, index, cur_indent, depth + 1)
    if _split_key_value(clean) is not None:
        return _parse_map(lines, index, cur_indent, depth + 1)
    return _parse_scalar(clean, depth + 1), index + 1


def _parse_seq(lines: list[tuple[int, str]], index: int, base_indent: int, depth: int):
    items = []
    pos = index
    while pos < len(lines):
        cur_indent, raw_body = lines[pos]
        if cur_indent < base_indent:
            break
        if cur_indent > base_indent:
            raise YAMLError("unexpected sequence indentation")
        clean = _strip_comment(raw_body)
        if not (clean == "-" or clean.startswith("- ")):
            break
        rest = clean[1:].strip()
        pos += 1
        if not rest:
            if pos < len(lines) and lines[pos][0] > base_indent:
                val, pos = _parse_node(lines, pos, base_indent + 1, depth + 1)
                items.append(val)
            else:
                items.append(None)
        elif rest in ("|", "|-", "|+", ">", ">-", ">+"):
            val, pos = _parse_block_scalar(lines, pos, base_indent, rest)
            items.append(val)
        else:
            kv = _split_key_value(rest)
            if kv is not None and not rest.startswith(("{", "[", '"', "'")):
                item_indent = cur_indent + 2
                entry = {}
                key = _parse_key(kv[0])
                val_str = kv[1]
                if val_str == "":
                    if pos < len(lines) and lines[pos][0] >= item_indent:
                        sub, pos = _parse_node(lines, pos, item_indent, depth + 1)
                        entry[key] = sub
                    else:
                        entry[key] = None
                elif val_str in ("|", "|-", "|+", ">", ">-", ">+"):
                    sub, pos = _parse_block_scalar(lines, pos, base_indent, val_str)
                    entry[key] = sub
                else:
                    entry[key] = _parse_scalar(val_str, depth + 1)
                if pos < len(lines) and lines[pos][0] >= item_indent:
                    more, pos = _parse_map(lines, pos, lines[pos][0], depth + 1)
                    if isinstance(more, dict):
                        entry.update(more)
                items.append(entry)
            else:
                items.append(_parse_scalar(rest, depth + 1))
    return items, pos


def _parse_map(lines: list[tuple[int, str]], index: int, base_indent: int, depth: int):
    mapping = {}
    pos = index
    while pos < len(lines):
        cur_indent, raw_body = lines[pos]
        if cur_indent < base_indent:
            break
        if cur_indent > base_indent:
            raise YAMLError("unexpected mapping indentation")
        clean = _strip_comment(raw_body)
        if clean == "-" or clean.startswith("- "):
            break
        kv = _split_key_value(clean)
        if kv is None:
            raise YAMLError("expected key: value in mapping")
        key = _parse_key(kv[0])
        if key == "<<":
            raise YAMLError("merge keys not supported")
        val_str = kv[1]
        pos += 1
        if val_str == "":
            if pos < len(lines) and lines[pos][0] > base_indent:
                next_indent, next_raw = lines[pos]
                next_clean = _strip_comment(next_raw)
                val, pos = _parse_node(lines, pos, next_indent, depth + 1)
                mapping[key] = val
                _ = next_clean
            elif pos < len(lines) and lines[pos][0] == base_indent and (
                _strip_comment(lines[pos][1]) == "-" or _strip_comment(lines[pos][1]).startswith("- ")
            ):
                # YAML allows indentless sequences directly under a mapping key (`key:\n- item`)
                val, pos = _parse_seq(lines, pos, base_indent, depth + 1)
                mapping[key] = val
            else:
                mapping[key] = None
        elif val_str in ("|", "|-", "|+", ">", ">-", ">+"):
            val, pos = _parse_block_scalar(lines, pos, base_indent, val_str)
            mapping[key] = val
        else:
            mapping[key] = _parse_scalar(val_str, depth + 1)
    return mapping, pos


def safe_load(stream):
    """Parse a UTF-8 YAML string (or `.read()` stream) within the safe configuration subset."""
    text = stream.read(MAX_BYTES + 1) if hasattr(stream, "read") else stream
    if isinstance(text, bytes):
        text = text.decode("utf-8", errors="strict")
    if not isinstance(text, str) or len(text) > MAX_BYTES:
        raise YAMLError("YAML input invalid or too large")
    raw_lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped in ("---", "") and not raw_lines:
            continue
        if stripped == "...":
            break
        raw_lines.append(line)
    lines = _prepare_lines("\n".join(raw_lines))
    if not lines:
        return None
    value, pos = _parse_node(lines, 0, lines[0][0], 0)
    if pos < len(lines):
        raise YAMLError("trailing unparsed YAML content")
    return value
