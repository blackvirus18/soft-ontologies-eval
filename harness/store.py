"""Structured data access.

Two views of the same CSVs:
  strict  loaded *through* ontology v1: only bound tables, and rows that break an enum or point at a
          dropped row are discarded at load time (the usual strict-extraction behaviour)
  full    every table and every row; tables and values the ontology does not know are flagged, not dropped
"""
import csv
import os
import sqlite3
import threading

import yaml

MAX_ROWS = 300


class DB:
    def __init__(self, conn, tables, notes, dropped):
        self.conn = conn
        self.tables = tables          # table name -> description line
        self.notes = notes            # extra schema notes for the prompt
        self.dropped = dropped        # table -> rows dropped at load (strict only)
        self.lock = threading.Lock()
        self._schema = None

    def schema_text(self):
        with self.lock:
            if self._schema is None:
                self._schema = self._build_schema()
            return self._schema

    def _build_schema(self):
        out = []
        for t, desc in self.tables.items():
            cols = [r[1] + " " + (r[2] or "TEXT") for r in self.conn.execute(f"PRAGMA table_info({t})")]
            sample = self.conn.execute(f"SELECT * FROM {t} LIMIT 2").fetchall()
            out.append(f"TABLE {t}  -- {desc}\n  columns: {', '.join(cols)}\n  sample: {sample}")
        if self.notes:
            out.append("NOTES:\n" + "\n".join(f"- {n}" for n in self.notes))
        return "\n".join(out)

    def query(self, sql):
        s = sql.strip().rstrip(";")
        if not s.lower().startswith(("select", "with")):
            return {"error": "only SELECT queries are allowed"}
        with self.lock:
            try:
                cur = self.conn.execute(s)
                cols = [d[0] for d in cur.description]
                rows = cur.fetchmany(MAX_ROWS + 1)
            except sqlite3.Error as e:
                return {"error": str(e)}
        return {"columns": cols, "rows": rows[:MAX_ROWS], "truncated": len(rows) > MAX_ROWS}


def _read(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def _num(v):
    if v == "":
        return None
    try:
        return int(v)
    except ValueError:
        try:
            return float(v)
        except ValueError:
            return v


def _load(conn, name, rows):
    if not rows:
        return
    cols = list(rows[0].keys())
    types = {}
    for c in cols:
        vals = [_num(r[c]) for r in rows if r[c] != ""]
        types[c] = "INTEGER" if vals and all(isinstance(v, int) for v in vals) else (
            "REAL" if vals and all(isinstance(v, (int, float)) for v in vals) else "TEXT")
    conn.execute(f"CREATE TABLE {name} ({', '.join(f'{c} {types[c]}' for c in cols)})")
    conn.executemany(f"INSERT INTO {name} VALUES ({','.join('?' * len(cols))})",
                     [[_num(r[c]) if types[c] != "TEXT" else (r[c] or None) for c in cols] for r in rows])


def load_ontology(root):
    name = os.environ.get("KESTREL_ONTOLOGY", "ontology_v1.yaml")
    with open(os.path.join(root, "ontology", name)) as f:
        return yaml.safe_load(f)


def load(root, mode):
    data = os.path.join(root, "corpus", "data")
    onto = load_ontology(root)
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    raw = {f[:-4]: _read(os.path.join(data, f)) for f in sorted(os.listdir(data)) if f.endswith(".csv")}
    bound = {v[:-4]: k for k, v in onto["bindings"].items()}
    dropped, notes = {}, []

    if mode == "strict":
        enums = onto["enums"]
        keep = dict(raw)
        cust = [r for r in raw["customers"] if r["tier"] in enums["Customer.tier"] and r["channel"] in enums["Customer.channel"]]
        cids = {r["customer_id"] for r in cust}
        prods = [r for r in raw["products"] if r["category"] in enums["Product.category"]]
        skus = {r["sku"] for r in prods}
        orders = [r for r in raw["orders"] if r["channel"] in enums["Order.channel"] and r["customer_id"] in cids]
        oids = {r["order_id"] for r in orders}
        keep.update(customers=cust, products=prods, orders=orders)
        for t in ("order_lines", "shipments", "invoice_lines", "discount_approvals"):
            keep[t] = [r for r in raw[t] if r["order_id"] in oids and r["sku"] in skus] if "sku" in raw[t][0] else [r for r in raw[t] if r["order_id"] in oids]
        keep["invoices"] = [r for r in raw["invoices"] if r["order_id"] in oids]
        for t in ("price_lists", "supplier_costs", "goods_receipts", "inventory_snapshots"):
            keep[t] = [r for r in raw[t] if r["sku"] in skus]
        cls_table = {c: f[:-4] for c, f in onto["bindings"].items()}
        handled = {"customers", "products", "orders"}
        for key, allowed in enums.items():
            cls, attr = key.split(".")
            t = cls_table.get(cls)
            if t in keep and t not in handled and keep[t] and attr in keep[t][0]:
                keep[t] = [r for r in keep[t] if r[attr] in allowed]
        if "subscriptions" in bound and "subscription_charges" in bound:
            sids = {r["subscription_id"] for r in keep["subscriptions"]}
            keep["subscription_charges"] = [r for r in raw["subscription_charges"] if r["subscription_id"] in sids]
        for cls in onto.get("closed_columns", []):
            t, spec = cls_table[cls], onto["classes"][cls]
            cols = set(spec["attributes"]) | set([spec["key"]] if isinstance(spec["key"], str) else spec["key"])
            keep[t] = [{k: v for k, v in r.items() if k in cols or k.endswith("_id")} for r in keep[t]]
        tables = {}
        for t in bound:
            _load(conn, t, keep[t])
            tables[t] = f"ontology class {bound[t]}"
            if len(keep[t]) < len(raw[t]):
                dropped[t] = len(raw[t]) - len(keep[t])
        _load(conn, "discount_policy", raw["discount_policy"])
        tables["discount_policy"] = "constraint C1 bands"
        notes.append(f"Only data that conforms to ontology v{onto['version']} is loaded.")
    elif mode == "open":   # ablation: every table, no ontology labels or notes
        tables = {}
        for t, rows in raw.items():
            _load(conn, t, rows)
            tables[t] = "table"
    else:
        tables = {}
        enums = onto["enums"]
        for t, rows in raw.items():
            _load(conn, t, rows)
            tables[t] = f"ontology class {bound[t]}" if t in bound else f"NOT IN ONTOLOGY v{onto['version']} (newer data; use it if relevant)"
        cls_table = {c: f[:-4] for c, f in onto["bindings"].items()}
        for key, allowed in enums.items():
            cls, attr = key.split(".")
            t = cls_table.get(cls)
            if t in raw and raw[t] and attr in raw[t][0]:
                extra = sorted({r[attr] for r in raw[t]} - set(allowed) - {""})
                if extra:
                    notes.append(f"{t}.{attr} contains values not in ontology v{onto['version']}: {extra}")
        for cls in onto.get("closed_columns", []):
            t, spec = cls_table[cls], onto["classes"][cls]
            known = set(spec["attributes"]) | set([spec["key"]] if isinstance(spec["key"], str) else spec["key"])
            extra = [c for c in raw[t][0] if c not in known and not c.endswith("_id")]
            if extra:
                notes.append(f"{t} has columns not in ontology v{onto['version']}: {extra}")
        if any(r["tier"] == "" for r in raw["customers"]) and "" not in enums["Customer.tier"]:
            notes.append("customers has rows with no tier (customer_id MKT, 'Marketplace buyers').")
    return DB(conn, tables, notes, dropped)
