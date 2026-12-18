"""The three systems under test.

A  plain RAG       BM25 over document chunks and serialised table rows, one answer call
B  strict ontology  planner must map the question onto ontology v1 or the system abstains; SQL over the
                    v1-filtered database; documents only if linked to an entity the question names
C  soft ontology    planner is a hint; SQL over the full database with unmapped tables flagged;
                    documents ranked by BM25 with an ontology boost; a judge checks the answer

All three get the same business glossary and the same answer format, so the comparison isolates retrieval.
"""
import json
import os
import time

import yaml

from . import llm
from .docs import BM25, Chunk, Linker, load_docs
from .store import load, load_ontology

GLOSSARY = """Company glossary (Kestrel Home Goods, calendar year 2025, USD):
- Invoiced revenue = sum of invoice line amounts by invoice date (after discounts, before marketplace fees).
- COGS = invoiced quantity x supplier unit cost in force on the invoice date. Gross margin % = (revenue - COGS) / revenue.
- Realised discount = 1 - sum(unit_price x qty) / sum(list_price x qty) over order lines booked in the period.
- An order is booked on orders.booked_on, fully shipped on the date of its last shipment once every line is complete,
  and invoiced on its first invoice date.
- Out of stock = an active product with zero on hand in the month-end inventory snapshot.
- Days to ship = days from booking to the final shipment of an order line.
- Negotiated discounts above the tier limit (Enterprise 20%, Mid-market 12%, SMB 5%) need an approval; promotions are exempt.
- Quarters: Q1 Jan-Mar, Q2 Apr-Jun, Q3 Jul-Sep, Q4 Oct-Dec."""

ANSWER_SYS = GLOSSARY + """

Answer the question using ONLY the evidence provided. Reply with one JSON object and nothing else:
{"answer_text": "...", "value": <number or null>, "items": [<strings>] or null, "abstain": <true|false>, "citations": ["..."]}
- value: when the question asks for one number. Plain number: no currency sign, no % sign, no thousands separators.
- items: when the question asks which/what things, or for one customer or product. Use names or ids exactly as they
  appear in the evidence. Use [] if the evidence shows that none qualify.
- answer_text: a short answer in words, including the reason when the question asks why.
- abstain: true when the evidence does not contain the answer. Never guess or estimate a figure.
- citations: the table names and document ids (for example "invoice_lines", "DOC-004") your answer relies on."""


def fmt_sql(results):
    out = []
    for q, r in results:
        if "error" in r:
            out.append(f"SQL: {q}\nERROR: {r['error']}")
        else:
            rows = "\n".join(" | ".join(str(v) for v in row) for row in r["rows"])
            out.append(f"SQL: {q}\nCOLUMNS: {' | '.join(r['columns'])}\n{rows}" + ("\n(truncated)" if r["truncated"] else ""))
    return "\n\n".join(out) if out else "(no query results)"


def fmt_docs(chunks):
    return "\n\n".join(f"[{c.source}] {c.text}" for c in chunks) if chunks else "(no documents)"


def answer(question, evidence, usage, extra=""):
    text = llm.complete(ANSWER_SYS, f"QUESTION: {question}\n\nEVIDENCE:\n{evidence}{extra}", usage, "answer", max_tokens=1200)
    a = llm.parse_json(text) or {"answer_text": text.strip(), "value": None, "items": None, "abstain": False, "citations": []}
    a.setdefault("citations", [])
    return a


class Base:
    name = ""

    def __init__(self, root):
        global ANSWER_SYS, SQL_SYS, JUDGE_SYS
        extra = os.path.join(root, "glossary.md")
        if os.path.exists(extra) and "Dataset glossary" not in ANSWER_SYS:   # dataset-specific business definitions
            add = "\n\nDataset glossary:\n" + open(extra).read().strip()
            ANSWER_SYS, SQL_SYS, JUDGE_SYS = ANSWER_SYS + add, SQL_SYS + add, JUDGE_SYS + add
        self.root = root
        self.onto = load_ontology(root)
        self.onto_text = yaml.safe_dump(self.onto, sort_keys=False)
        self.chunks = load_docs(root)

    def run(self, qid, question):
        usage = llm.Usage()
        t0 = time.time()
        a, trace = self.solve(question, usage)
        return {"id": qid, "system": self.name, "answer": a, "trace": trace,
                "usage": usage.as_dict(), "latency_s": round(time.time() - t0, 2)}


# ------------------------------------------------------------------ A: plain RAG
class PlainRAG(Base):
    name = "A_plain_rag"
    K = 30

    def __init__(self, root):
        super().__init__(root)
        db = load(root, "full")
        rows = []
        for t in db.tables:
            cur = db.conn.execute(f"SELECT * FROM {t}")
            cols = [d[0] for d in cur.description]
            for i, r in enumerate(cur.fetchall()):
                rows.append(Chunk(f"{t}#{i}", t, f"{t} row: " + "; ".join(f"{c}={v}" for c, v in zip(cols, r) if v is not None)))
        self.index = BM25(self.chunks + rows)

    def solve(self, question, usage):
        hits = [c for c, _ in self.index.search(question, self.K)]
        ev = "\n".join(f"[{c.source}] {c.text}" for c in hits)
        return answer(question, ev, usage), {"retrieved": [c.id for c in hits]}


# ------------------------------------------------------------------ shared SQL step
SQL_SYS = GLOSSARY + """

You write SQLite queries to fetch the data needed to answer a question. Dates are TEXT 'YYYY-MM-DD'.
Use strftime or substr for months. Reply with one JSON object and nothing else:
{"queries": ["SELECT ...", ...]}
At most 3 queries, each returning a small result (aggregate in SQL; never select whole tables).
Return {"queries": []} if the database cannot help."""


def sql_step(db, question, usage, context=""):
    prompt = f"SCHEMA:\n{db.schema_text()}\n{context}\nQUESTION: {question}"
    plan = llm.parse_json(llm.complete(SQL_SYS, prompt, usage, "sql", max_tokens=1200)) or {}
    queries = [q for q in plan.get("queries", []) if isinstance(q, str)][:3]
    results = [(q, db.query(q)) for q in queries]
    errors = [f"{q}\n-> {r['error']}" for q, r in results if "error" in r]
    if errors:   # one repair round
        fix = llm.parse_json(llm.complete(SQL_SYS, prompt + "\n\nThese queries failed; fix them:\n" + "\n".join(errors),
                                          usage, "sql", max_tokens=1200)) or {}
        fixed = [q for q in fix.get("queries", []) if isinstance(q, str)][:3]
        if fixed:
            results = [(q, r) for q, r in results if "error" not in r] + [(q, db.query(q)) for q in fixed]
    return results


PLAN_SYS = """You map business questions onto an ontology. Reply with one JSON object and nothing else:
{"mappable": true|false, "classes": [...], "entities": [...], "missing": "...", "reason": "..."}
- classes: ontology classes the answer depends on.
- entities: specific names the question mentions (customers, products, SKUs, categories, promotions).
- mappable: false if answering needs any class, attribute, relation or enum value the ontology does not define;
  then name it in "missing". Questions about why something happened are mappable only if the classes involved exist."""


def plan(onto_text, question, usage):
    p = llm.parse_json(llm.complete(PLAN_SYS, f"ONTOLOGY:\n{onto_text}\n\nQUESTION: {question}", usage, "planner", max_tokens=600))
    return p or {"mappable": True, "classes": [], "entities": []}


# ------------------------------------------------------------------ B: strict ontology
class StrictOntology(Base):
    name = "B_strict_ontology"
    K_DOCS = 5

    def __init__(self, root):
        super().__init__(root)
        self.db = load(root, "strict")
        self.linker = Linker(self.db)
        self.index = BM25(self.chunks)
        self.chunk_ents = [self.linker.link(c.text) for c in self.chunks]

    def solve(self, question, usage):
        p = plan(self.onto_text, question, usage)
        trace = {"plan": p, "dropped_at_load": self.db.dropped}
        if not p.get("mappable", True):
            trace["abstained_at"] = "planner"
            return {"answer_text": f"Outside ontology v1: {p.get('missing', '')}", "value": None, "items": None,
                    "abstain": True, "citations": []}, trace
        results = sql_step(self.db, question, usage, f"\nONTOLOGY CLASSES IN PLAY: {p.get('classes')}\n")
        ents = self.linker.link(question + " " + " ".join(map(str, p.get("entities", []))))
        allowed = {i for i, e in enumerate(self.chunk_ents) if e & ents}       # hard filter: type-linked docs only
        docs = [c for c, _ in self.index.search(question, self.K_DOCS, allowed=allowed)] if allowed else []
        trace.update(queries=[q for q, _ in results], sql_errors=sum("error" in r for _, r in results),
                     docs=[c.id for c in docs], linked_entities=sorted(map(list, ents)))
        if not any("error" not in r for _, r in results) and not docs:   # a query that ran is evidence, even with zero rows
            trace["abstained_at"] = "no_evidence"
            return {"answer_text": "No ontology-grounded evidence found.", "value": None, "items": None,
                    "abstain": True, "citations": []}, trace
        ev = "DATABASE RESULTS:\n" + fmt_sql(results) + "\n\nDOCUMENTS:\n" + fmt_docs(docs)
        return answer(question, ev, usage), trace


# ------------------------------------------------------------------ C: soft ontology
JUDGE_SYS = GLOSSARY + """

You check a draft answer against its evidence. Reply with one JSON object and nothing else:
{"supported": true|false, "problems": "..."}
supported=false if any figure, name or reason in the draft is not backed by the evidence, if the draft guesses,
or if the draft abstains although the evidence clearly contains the answer."""


class SoftOntology(Base):
    name = "C_soft_ontology"
    K_SEARCH, K_DOCS, BOOST = 15, 6, 0.5
    USE_JUDGE = True

    def __init__(self, root):
        super().__init__(root)
        self.db = load(root, "full")
        self.linker = Linker(self.db)
        self.index = BM25(self.chunks)
        self.chunk_ents = [self.linker.link(c.text) for c in self.chunks]

    def solve(self, question, usage):
        p = plan(self.onto_text, question, usage)          # a hint, never a gate
        ctx = f"\nONTOLOGY HINT (classes likely involved): {p.get('classes')}. Tables marked NOT IN ONTOLOGY v1 hold newer data.\n"
        results = sql_step(self.db, question, usage, ctx)
        ents = self.linker.link(question + " " + " ".join(map(str, p.get("entities", []))))
        hits = self.index.search(question, self.K_SEARCH)
        top = max([s for _, s in hits], default=1) or 1
        idx = {id(c): i for i, c in enumerate(self.chunks)}
        ranked = sorted(hits, key=lambda h: -(h[1] / top + self.BOOST * bool(self.chunk_ents[idx[id(h[0])]] & ents)))
        docs = [c for c, _ in ranked[:self.K_DOCS]]
        ev = "DATABASE RESULTS:\n" + fmt_sql(results) + "\n\nDOCUMENTS:\n" + fmt_docs(docs)
        a = answer(question, ev, usage)
        if not self.USE_JUDGE:
            return a, {"plan": p, "queries": [q for q, _ in results], "sql_errors": sum("error" in r for _, r in results),
                       "docs": [c.id for c in docs]}
        j = llm.parse_json(llm.complete(JUDGE_SYS, f"QUESTION: {question}\n\nEVIDENCE:\n{ev}\n\nDRAFT:\n{json.dumps(a)}",
                                        usage, "judge", max_tokens=500)) or {"supported": True}
        trace = {"plan": p, "queries": [q for q, _ in results], "sql_errors": sum("error" in r for _, r in results),
                 "docs": [c.id for c in docs], "judge": j}
        if not j.get("supported", True):
            a = answer(question, ev, usage, f"\n\nA reviewer found problems with a first draft: {j.get('problems')}\n"
                                            "Fix them, or abstain if the evidence cannot support an answer.")
            trace["revised"] = True
        return a, trace


# ------------------------------------------------------------------ ablations: each adds one piece on the way to C
class OpenRetrieval(Base):
    """Ablation 1: no ontology at all. SQL over every table (no ontology labels) plus plain BM25 documents."""
    name = "O_open_retrieval"
    K_DOCS = 6

    def __init__(self, root):
        super().__init__(root)
        self.db = load(root, "open")
        self.index = BM25(self.chunks)

    def solve(self, question, usage):
        results = sql_step(self.db, question, usage)
        docs = [c for c, _ in self.index.search(question, self.K_DOCS)]
        ev = "DATABASE RESULTS:\n" + fmt_sql(results) + "\n\nDOCUMENTS:\n" + fmt_docs(docs)
        return answer(question, ev, usage), {"queries": [q for q, _ in results],
                                             "sql_errors": sum("error" in r for _, r in results),
                                             "docs": [c.id for c in docs]}


class DualUnion(SoftOntology):
    """Ablation 3: ontology path (planner hint, flagged schema) plus open path, simple union: no ontology boost, no judge."""
    name = "U_dual_union"
    BOOST = 0.0
    USE_JUDGE = False


class DualRanked(SoftOntology):
    """Ablation 4: dual retrieval with ontology ranking, no judge."""
    name = "R_dual_ranked"
    USE_JUDGE = False


SYSTEMS = {"A": PlainRAG, "B": StrictOntology, "C": SoftOntology,
           "O": OpenRetrieval, "U": DualUnion, "R": DualRanked}
