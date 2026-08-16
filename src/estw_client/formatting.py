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


# --- Requests ("Anträge", epilot schema "opportunity") - domain-specific rendering ---
#
# `list_requests()`'s raw response is deeply nested (`groups[].results[]`,
# plus a separate top-level `includes.active_workflow` keyed by entity id
# for the status) and far too verbose for a terminal - mirrors the portal's
# own grouped list view, not something you'd want to read as-is. These two
# functions curate that down to one line per request (`short=True`) or one
# short paragraph (`short=False`), the same idea as bayernwerk-client's
# `map.formatting.render_orders`.

_REQUEST_HEADLINE_FIELDS = ("status", "_created_at", "opportunity_number", "_title")


def flatten_requests(list_requests_response: dict[str, Any]) -> list[dict[str, Any]]:
    """Flatten `list_requests()`'s `groups[].results[]` into one dict per
    request, with `status` merged in from the separate `includes.active_workflow`
    map (keyed by entity id) so callers don't need to know about that split.
    """
    statuses = list_requests_response.get("includes", {}).get("active_workflow", {})
    items = []
    for group in list_requests_response.get("groups", []):
        for item in group.get("results", []):
            status = (statuses.get(item.get("_id")) or {}).get("status")
            items.append({**item, "status": status})
    return items


def render_requests(items: list[dict[str, Any]], *, short: bool = False) -> str:
    """Human-readable rendering of `flatten_requests(list_requests())`.

    `short=True` prints only the headline per request (no indented details),
    one per line rather than separated by a blank line.
    """
    if not items:
        return "(leer)"
    separator = "\n" if short else "\n\n"
    return separator.join(_render_request(item, short=short) for item in items)


def _render_request(item: dict[str, Any], *, short: bool = False) -> str:
    status = item.get("status") or "-"
    date = _short_date(item.get("_created_at"))
    number = item.get("opportunity_number", "-")
    title = item.get("_title", "-")

    headline = f"{status} | {date} | {number} | {title}"
    if short:
        return headline

    rest = {
        key: value
        for key, value in item.items()
        if key not in _REQUEST_HEADLINE_FIELDS and key not in ("_schema", "_org")
    }
    details = format_dict(rest, indent=1) if rest else ""
    return f"{headline}\n{details}" if details else headline


def _short_date(value: Any) -> str:
    if not isinstance(value, str):
        return "-"
    date_part = value.split("T", 1)[0]
    year, _, rest = date_part.partition("-")
    month, _, day = rest.partition("-")
    if not (year and month and day):
        return date_part
    return f"{day}.{month}.{year}"
