"""Generic, schema-less human-readable rendering for CLI output.

Response shapes vary per endpoint and can change over time, so this renders
whatever comes back - a list of dicts as one indented paragraph per item, a
single dict as indented key/value lines - rather than assuming fixed columns
or fields.
"""

from __future__ import annotations

from typing import Any


def format_result(data: Any) -> str:
    if isinstance(data, list):
        if not data:
            return "(leer)"
        if all(isinstance(item, dict) for item in data):
            return format_list(data)
        return "\n".join(str(item) for item in data)
    if isinstance(data, dict):
        return format_dict(data)
    return str(data)


def format_list(items: list[dict[str, Any]]) -> str:
    """One numbered paragraph per item, full contents indented via `format_dict`."""
    blocks = []
    for i, item in enumerate(items, start=1):
        body = format_dict(item, indent=1)
        blocks.append(f"[{i}]\n{body}" if body else f"[{i}]")
    return "\n\n".join(blocks)


def format_dict(obj: dict[str, Any], indent: int = 0) -> str:
    pad = "  " * indent
    lines: list[str] = []
    for key, value in obj.items():
        if isinstance(value, dict):
            if not value:
                lines.append(f"{pad}{key}: {{}}")
            else:
                lines.append(f"{pad}{key}:")
                lines.append(format_dict(value, indent + 1))
        elif isinstance(value, list):
            if not value:
                lines.append(f"{pad}{key}: []")
            elif all(isinstance(item, dict) for item in value):
                lines.append(f"{pad}{key}:")
                for i, item in enumerate(value):
                    lines.append(f"{pad}  [{i}]")
                    lines.append(format_dict(item, indent + 2))
            else:
                lines.append(f"{pad}{key}: {', '.join(str(item) for item in value)}")
        else:
            lines.append(f"{pad}{key}: {_scalar(value)}")
    return "\n".join(lines)


def _scalar(value: Any) -> str:
    return "" if value is None else str(value)
