from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from typing import Any

from .btree import BTree
from .pager import Pager
from .sql import parse


@dataclass
class TableMeta:
    name: str
    columns: list[str]
    pk_column: str = "id"
    indexes: dict[str, str] = field(default_factory=dict)


class Database:
    def __init__(self, path: str):
        self.path = path
        self.wal_path = f"{path}.wal"
        self.meta_path = f"{path}.meta.json"
        self.pager = Pager(path)
        self.pager.open()
        self.tree = BTree(self.pager, self.pager.header.root_page)
        self.tables: dict[str, TableMeta] = self._load_meta()
        self.secondary: dict[str, dict[str, dict[str, list[int]]]] = {}
        self._load_secondary()
        self.in_tx = False
        self.tx_ops: list[dict[str, Any]] = []
        self._recover_wal()

    def close(self):
        self._save_meta()
        self.pager.flush()
        self.pager.close()

    def execute(self, sql: str):
        stmt = parse(sql)
        if stmt.kind == "begin":
            self.in_tx = True
            self.tx_ops = []
            self._wal_append({"op": "BEGIN"})
            return "BEGIN"
        if stmt.kind == "rollback":
            self.in_tx = False
            self.tx_ops = []
            open(self.wal_path, "w", encoding="utf-8").close()
            return "ROLLBACK"
        if stmt.kind == "commit":
            for op in self.tx_ops:
                self._apply_mutation(op)
            self._wal_append({"op": "COMMIT"})
            self.in_tx = False
            self.tx_ops = []
            self._checkpoint_wal()
            return "COMMIT"

        if stmt.kind in {"insert", "update", "delete", "create_table", "create_index"}:
            op = {"kind": stmt.kind, "data": stmt.data}
            if self.in_tx:
                self.tx_ops.append(op)
                self._wal_append(op)
                return f"QUEUED {stmt.kind.upper()}"
            self._wal_append(op)
            result = self._apply_mutation(op)
            self._checkpoint_wal()
            return result

        if stmt.kind == "select":
            return self._select(stmt.data, include_internal=False)

        raise ValueError("Unhandled statement")

    def _apply_mutation(self, op: dict[str, Any]):
        kind = op["kind"]
        data = op["data"]
        if kind == "create_table":
            table = data["table"]
            cols = [c.split()[0] for c in data["columns"]]
            self.tables[table] = TableMeta(name=table, columns=cols, pk_column=cols[0])
            self._save_meta()
            return f"TABLE {table} CREATED"

        if kind == "create_index":
            table, index, column = data["table"], data["index"], data["column"]
            self.tables[table].indexes[index] = column
            self.secondary.setdefault(table, {})[index] = {}
            for _, row in self.tree.scan():
                if row.get("__table") != table:
                    continue
                self.secondary[table][index].setdefault(str(row[column]), []).append(row[self.tables[table].pk_column])
            self._save_meta()
            return f"INDEX {index} CREATED"

        if kind == "insert":
            table = data["table"]
            tm = self.tables[table]
            vals = data["values"]
            row = {tm.columns[i]: vals[i] for i in range(len(tm.columns))}
            row["__table"] = table
            key = int(row[tm.pk_column])
            self.tree.insert(key, row)
            for idx, col in tm.indexes.items():
                self.secondary.setdefault(table, {}).setdefault(idx, {}).setdefault(str(row[col]), []).append(key)
            self.pager.flush()
            return "1 ROW INSERTED"

        if kind == "update":
            table = data["table"]
            rows = self._select({"table": table, "where": data["where"]}, include_internal=True)
            count = 0
            for row in rows:
                row[data["column"]] = data["value"]
                key = int(row[self.tables[table].pk_column])
                self.tree.update(key, row)
                count += 1
            self.pager.flush()
            return f"{count} ROWS UPDATED"

        if kind == "delete":
            table = data["table"]
            rows = self._select({"table": table, "where": data["where"]}, include_internal=True)
            count = 0
            for row in rows:
                key = int(row[self.tables[table].pk_column])
                if self.tree.delete(key):
                    count += 1
            self.pager.flush()
            return f"{count} ROWS DELETED"

    def _select(self, data, include_internal: bool):
        table = data["table"]
        where = data.get("where")
        tm = self.tables[table]

        candidate_keys = None
        if where:
            for idx, col in tm.indexes.items():
                if col == where["column"]:
                    candidate_keys = self.secondary.get(table, {}).get(idx, {}).get(str(where["value"]), [])
                    break

        rows = []
        if candidate_keys is not None:
            for key in candidate_keys:
                row = self.tree.search(int(key))
                if row and row.get("__table") == table:
                    if include_internal:
                        rows.append(dict(row))
                    else:
                        rows.append({k: v for k, v in row.items() if not k.startswith("__")})
            return rows

        for _, row in self.tree.scan():
            if row.get("__table") != table:
                continue
            if where and row.get(where["column"]) != where["value"]:
                continue
            if include_internal:
                rows.append(dict(row))
            else:
                rows.append({k: v for k, v in row.items() if not k.startswith("__")})
        return rows

    def _load_meta(self):
        if not os.path.exists(self.meta_path):
            return {}
        with open(self.meta_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        return {k: TableMeta(**v) for k, v in raw.items()}

    def _save_meta(self):
        raw = {k: v.__dict__ for k, v in self.tables.items()}
        with open(self.meta_path, "w", encoding="utf-8") as f:
            json.dump(raw, f, indent=2)

    def _load_secondary(self):
        sidecar = self.path + ".indexes.json"
        if os.path.exists(sidecar):
            with open(sidecar, "r", encoding="utf-8") as f:
                self.secondary = json.load(f)

    def _save_secondary(self):
        sidecar = self.path + ".indexes.json"
        with open(sidecar, "w", encoding="utf-8") as f:
            json.dump(self.secondary, f)

    def _wal_append(self, record: dict[str, Any]):
        with open(self.wal_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

    def _checkpoint_wal(self):
        self._save_meta()
        self._save_secondary()
        self.pager.flush()
        open(self.wal_path, "w", encoding="utf-8").close()

    def _recover_wal(self):
        if not os.path.exists(self.wal_path):
            return
        with open(self.wal_path, "r", encoding="utf-8") as f:
            lines = [json.loads(l) for l in f if l.strip()]
        if not lines:
            return

        staged = []
        in_tx = False
        for rec in lines:
            if rec.get("op") == "BEGIN":
                in_tx = True
                staged = []
                continue
            if rec.get("op") == "COMMIT":
                for op in staged:
                    self._apply_mutation(op)
                in_tx = False
                staged = []
                continue
            if "kind" in rec:
                if in_tx:
                    staged.append(rec)
                else:
                    self._apply_mutation(rec)
        self._checkpoint_wal()
