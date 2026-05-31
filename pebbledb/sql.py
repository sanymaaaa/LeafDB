from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any


@dataclass
class Statement:
    kind: str
    data: dict[str, Any]


def parse(sql: str) -> Statement:
    s = sql.strip().rstrip(";")
    upper = s.upper()

    if upper == "BEGIN":
        return Statement("begin", {})
    if upper == "COMMIT":
        return Statement("commit", {})
    if upper == "ROLLBACK":
        return Statement("rollback", {})

    m = re.match(r"CREATE\s+TABLE\s+(\w+)\s*\((.+)\)$", s, re.I)
    if m:
        cols = [c.strip() for c in m.group(2).split(",")]
        return Statement("create_table", {"table": m.group(1), "columns": cols})

    m = re.match(r"CREATE\s+INDEX\s+(\w+)\s+ON\s+(\w+)\s*\((\w+)\)$", s, re.I)
    if m:
        return Statement("create_index", {"index": m.group(1), "table": m.group(2), "column": m.group(3)})

    m = re.match(r"INSERT\s+INTO\s+(\w+)\s+VALUES\s*\((.+)\)$", s, re.I)
    if m:
        vals = _split_csv(m.group(2))
        return Statement("insert", {"table": m.group(1), "values": [_lit(v) for v in vals]})

    m = re.match(r"SELECT\s+\*\s+FROM\s+(\w+)(?:\s+WHERE\s+(.+))?$", s, re.I)
    if m:
        return Statement("select", {"table": m.group(1), "where": _parse_where(m.group(2)) if m.group(2) else None})

    m = re.match(r"UPDATE\s+(\w+)\s+SET\s+(\w+)\s*=\s*(.+?)\s+WHERE\s+(.+)$", s, re.I)
    if m:
        return Statement("update", {
            "table": m.group(1), "column": m.group(2), "value": _lit(m.group(3)), "where": _parse_where(m.group(4))
        })

    m = re.match(r"DELETE\s+FROM\s+(\w+)(?:\s+WHERE\s+(.+))?$", s, re.I)
    if m:
        return Statement("delete", {"table": m.group(1), "where": _parse_where(m.group(2)) if m.group(2) else None})

    raise ValueError(f"Unsupported SQL: {sql}")


def _parse_where(expr: str):
    m = re.match(r"(\w+)\s*=\s*(.+)$", expr.strip(), re.I)
    if not m:
        raise ValueError("Only equality WHERE supported")
    return {"column": m.group(1), "value": _lit(m.group(2))}


def _split_csv(s: str):
    out, cur, in_str = [], "", False
    for ch in s:
        if ch == "'":
            in_str = not in_str
            cur += ch
        elif ch == "," and not in_str:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def _lit(v: str):
    v = v.strip()
    if v.startswith("'") and v.endswith("'"):
        return v[1:-1]
    if v.isdigit() or (v.startswith("-") and v[1:].isdigit()):
        return int(v)
    return v
