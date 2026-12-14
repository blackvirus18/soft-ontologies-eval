"""Document chunks, a small BM25 index, and an entity linker shared by all three systems."""
import math
import os
import re
from collections import Counter, defaultdict

TOKEN = re.compile(r"[a-z0-9]+(?:-[0-9]+)?")
STOP = set("the a an and or of to in on for is are was were be by with at from as this that it its we our you your all any".split())


def stem(t):
    if len(t) > 4 and not t[-1].isdigit():
        for suf, rep in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
            if t.endswith(suf) and len(t) - len(suf) >= 3:
                return t[: len(t) - len(suf)] + rep
    return t


def tokens(text):
    return [stem(t) for t in TOKEN.findall(text.lower()) if t not in STOP]


class Chunk:
    def __init__(self, cid, source, text, meta=None):
        self.id, self.source, self.text, self.meta = cid, source, text, meta or {}


def load_docs(root):
    folder = os.path.join(root, "corpus", "docs")
    chunks = []
    for f in sorted(os.listdir(folder)):
        raw = open(os.path.join(folder, f)).read()
        _, front, body = raw.split("---", 2)
        meta = dict(line.split(": ", 1) for line in front.strip().splitlines())
        head = f"{meta['title']} ({meta['type']}, {meta['date']}, {meta['author']})"
        paras = [p.strip() for p in body.strip().split("\n\n") if p.strip()]
        buf, n = [], 0
        for p in paras:                      # pack paragraphs into chunks of about 700 characters
            buf.append(p)
            if sum(len(b) for b in buf) > 700:
                chunks.append(Chunk(f"{meta['doc_id']}#{n}", meta["doc_id"], head + "\n" + "\n\n".join(buf), meta))
                buf, n = [], n + 1
        if buf:
            chunks.append(Chunk(f"{meta['doc_id']}#{n}", meta["doc_id"], head + "\n" + "\n\n".join(buf), meta))
    return chunks


class BM25:
    def __init__(self, chunks, k1=1.4, b=0.75):
        self.chunks = chunks
        self.k1, self.b = k1, b
        self.tf = [Counter(tokens(c.text)) for c in chunks]
        self.len = [sum(t.values()) for t in self.tf]
        self.avg = sum(self.len) / max(1, len(self.len))
        df = Counter()
        self.post = defaultdict(list)
        for i, t in enumerate(self.tf):
            for w in t:
                df[w] += 1
                self.post[w].append(i)
        n = len(chunks)
        self.idf = {w: math.log(1 + (n - d + 0.5) / (d + 0.5)) for w, d in df.items()}

    def search(self, query, k=10, allowed=None):
        scores = defaultdict(float)
        for w in set(tokens(query)):
            for i in self.post.get(w, ()):
                if allowed is not None and i not in allowed:
                    continue
                tf = self.tf[i][w]
                scores[i] += self.idf[w] * tf * (self.k1 + 1) / (tf + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
        best = sorted(scores.items(), key=lambda x: -x[1])[:k]
        return [(self.chunks[i], s) for i, s in best]


class Linker:
    """Links text to ontology entities by exact names: SKUs, product names, categories, customers, promotions."""

    def __init__(self, db):
        q = lambda sql: db.conn.execute(sql).fetchall()
        self.names = []
        for sku, name, cat in q("SELECT sku, name, category FROM products"):
            self.names += [(sku.lower(), ("Product", sku)), (name.lower(), ("Product", sku))]
        for (cat,) in q("SELECT DISTINCT category FROM products"):
            self.names.append((cat.lower(), ("Category", cat)))
        for cid, name in q("SELECT customer_id, name FROM customers"):
            self.names.append((name.lower(), ("Customer", cid)))
        for pid, name in q("SELECT promo_id, name FROM promotions"):
            self.names.append((name.lower(), ("Promotion", pid)))
        norm = lambda n: re.sub(r"[^a-z0-9\- ]", " ", n).strip()
        self.names = [(norm(n), e) for n, e in self.names]
        self.names.sort(key=lambda x: -len(x[0]))

    def link(self, text):
        t = " " + re.sub(r"[^a-z0-9\- ]", " ", text.lower()) + " "
        found = set()
        for name, ent in self.names:
            if f" {name} " in t:
                found.add(ent)
        return found
