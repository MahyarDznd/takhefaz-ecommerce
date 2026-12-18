"""Read-only browser for every table of the old WordPress database."""

from __future__ import annotations

from django.core.exceptions import PermissionDenied
from django.db import connection
from django.shortcuts import render

from . import wordpress as wp_bridge

PER_PAGE = 50


def _cell(value) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, (bytes, bytearray)):
        try:
            value = value.decode("utf-8", errors="replace")
        except Exception:
            value = repr(value)
    text = str(value).replace("\r\n", "\n").replace("\r", "\n")
    if len(text) > 400:
        return text[:400] + "…"
    return text


def legacy_database(request):
    if not request.user.is_staff:
        raise PermissionDenied
    tables = wp_bridge.legacy_table_names()
    selected = (request.GET.get("table") or "").strip()
    if selected not in tables:
        selected = wp_bridge.wp_table("posts") if wp_bridge.wp_table("posts") in tables else (tables[0] if tables else "")

    columns = []
    rows = []
    total = 0
    pages = 1
    page = 1
    error = ""
    if selected:
        quoted = connection.ops.quote_name(selected)
        try:
            try:
                page = max(1, int(request.GET.get("page", "1")))
            except (TypeError, ValueError):
                page = 1
            with connection.cursor() as cursor:
                cursor.execute(f"SELECT COUNT(*) FROM {quoted}")
                total = int(cursor.fetchone()[0] or 0)
                pages = max(1, (total + PER_PAGE - 1) // PER_PAGE)
                page = min(page, pages)
                offset = (page - 1) * PER_PAGE
                cursor.execute(f"SELECT * FROM {quoted} LIMIT %s OFFSET %s", [PER_PAGE, offset])
                columns = [col[0] for col in cursor.description or []]
                rows = [[_cell(value) for value in row] for row in cursor.fetchall()]
        except Exception as exc:
            error = str(exc)

    context = {
        "title": "دیتابیس قدیمی وردپرس",
        "tables": tables,
        "selected": selected,
        "columns": columns,
        "rows": rows,
        "total": total,
        "page": page,
        "pages": pages,
        "error": error,
        "available": bool(tables),
    }
    return render(request, "admin/legacy_database.html", context)
