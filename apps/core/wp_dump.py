"""Import the MySQL/MariaDB WordPress dump into local SQLite tables.

This lets the site be tested on a laptop without installing MySQL. It creates
the same ``wp_*`` tables (all of them) in ``db.sqlite3`` from
``takhefaz_new.sql`` so the normal importer, admin and database browser work
exactly as they do on the production MySQL database.
"""

from __future__ import annotations

import re
import sqlite3

_ESCAPES = {
    "0": "\x00",
    "b": "\b",
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "Z": "\x1a",
    "\\": "\\",
    "'": "'",
    '"': '"',
}

_CREATE_RE = re.compile(r"CREATE TABLE `([^`]+)` \(")
_COLUMN_RE = re.compile(r"\s*`([^`]+)`\s+(.+)")
_INSERT_RE = re.compile(r"INSERT INTO `([^`]+)` VALUES(.*)")


def is_lfs_pointer(path: str) -> bool:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            head = f.read(200)
    except OSError:
        return False
    return "git-lfs.github.com/spec" in head


def parse_tuple(s: str) -> list:
    """Parse one MySQL tuple like ``(1, 'متن', NULL)`` into Python values."""
    i = 1
    n = len(s)
    values = []
    while i < n:
        ch = s[i]
        if ch in " \t\r\n":
            i += 1
            continue
        if ch == ")":
            break
        if ch == ",":
            i += 1
            continue
        if ch == "'":
            i += 1
            buf = []
            while i < n:
                c = s[i]
                if c == "\\":
                    if i + 1 < n:
                        buf.append(_ESCAPES.get(s[i + 1], s[i + 1]))
                        i += 2
                    else:
                        i += 1
                elif c == "'":
                    if i + 1 < n and s[i + 1] == "'":
                        buf.append("'")
                        i += 2
                    else:
                        i += 1
                        break
                else:
                    buf.append(c)
                    i += 1
            values.append("".join(buf))
        else:
            j = i
            while j < n and s[j] not in ",)":
                j += 1
            token = s[i:j].strip()
            if token.upper() == "NULL":
                values.append(None)
            elif re.fullmatch(r"-?\d+", token):
                values.append(int(token))
            elif re.fullmatch(r"-?\d+\.\d+", token):
                values.append(float(token))
            else:
                values.append(token)
            i = j
    return values


def read_table_columns(path: str) -> dict[str, list[tuple[str, str]]]:
    """Read column definitions of every CREATE TABLE in the dump."""
    tables: dict[str, list[tuple[str, str]]] = {}
    current = None
    cols: list[tuple[str, str]] = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if current is None:
                m = _CREATE_RE.match(line)
                if m:
                    current = m.group(1)
                    cols = []
                continue
            if line.startswith(")"):
                tables[current] = cols
                current = None
                cols = []
                continue
            m = _COLUMN_RE.match(line)
            if m:
                cols.append((m.group(1), m.group(2).strip().rstrip(",")))
    return tables


def _quote(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def load_dump_into_sqlite(path: str, db_path: str, prefix: str = "wp_") -> dict[str, int]:
    """Create all ``prefix*`` tables in SQLite and fill them from the dump.

    Existing ``prefix*`` tables in ``db_path`` are replaced. Other tables
    (Django's own tables) are not touched.
    """
    all_tables = read_table_columns(path)
    selected = {name: cols for name, cols in all_tables.items() if name.startswith(prefix)}
    if not selected:
        raise ValueError(f"هیچ جدول {prefix}* در فایل SQL پیدا نشد.")

    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("PRAGMA synchronous = OFF")
        conn.execute("PRAGMA journal_mode = MEMORY")
        cur = conn.cursor()
        for name, cols in selected.items():
            if not cols:
                continue
            cur.execute(f"DROP TABLE IF EXISTS {_quote(name)}")
            auto_cols = [c for c, t in cols if "auto_increment" in t.lower()]
            defs = []
            for cname, ctype in cols:
                base = ctype.split()[0].lower()
                if cname in auto_cols and len(auto_cols) == 1:
                    decl = "INTEGER PRIMARY KEY AUTOINCREMENT"
                elif base in ("int", "bigint", "mediumint", "smallint", "tinyint"):
                    decl = "INTEGER"
                elif base in ("decimal", "numeric", "float", "double"):
                    decl = "REAL"
                else:
                    decl = "TEXT"
                defs.append(f"{_quote(cname)} {decl}")
            cur.execute(f"CREATE TABLE {_quote(name)} ({', '.join(defs)})")
        conn.commit()

        insert_sql = {}
        for name, cols in selected.items():
            if not cols:
                continue
            col_sql = ", ".join(_quote(c) for c, _ in cols)
            qmarks = ", ".join("?" for _ in cols)
            insert_sql[name] = f"INSERT INTO {_quote(name)} ({col_sql}) VALUES ({qmarks})"

        counts = {name: 0 for name in selected}
        active_table = None
        batch: list[tuple] = []
        batch_table = None

        def flush():
            nonlocal batch, batch_table
            if batch and batch_table and batch_table in insert_sql:
                cur.executemany(insert_sql[batch_table], batch)
                counts[batch_table] += len(batch)
                if counts[batch_table] % 5000 < len(batch):
                    conn.commit()
            batch = []

        def add_row(table: str, values: list):
            nonlocal batch_table
            cols = selected.get(table)
            if not cols:
                return
            if len(values) != len(cols):
                values = (list(values) + [None] * len(cols))[: len(cols)]
            if batch_table != table:
                flush()
                batch_table = table
            batch.append(tuple(values))
            if len(batch) >= 1000:
                flush()

        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for raw_line in f:
                line = raw_line.rstrip("\r\n")
                if line.startswith("INSERT INTO `"):
                    m = _INSERT_RE.match(line)
                    if not m:
                        continue
                    table = m.group(1)
                    rest = m.group(2).strip()
                    if table not in selected:
                        flush()
                        active_table = None
                        continue
                    active_table = table
                    if rest.startswith("("):
                        add_row(table, parse_tuple(rest))
                        if rest.endswith(";"):
                            flush()
                            active_table = None
                elif line.startswith("(") and active_table:
                    add_row(active_table, parse_tuple(line))
                    if line.rstrip().endswith(";"):
                        flush()
                        active_table = None
        flush()
        conn.commit()
        return counts
    finally:
        conn.close()
