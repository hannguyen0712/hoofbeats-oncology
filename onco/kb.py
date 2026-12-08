from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

ROOT = "HP:0000118"
FREQ_TERMS = {"HP:0040280": 1.0, "HP:0040281": 0.895, "HP:0040282": 0.545,
              "HP:0040283": 0.17, "HP:0040284": 0.025, "HP:0040285": 0.0}


@dataclass
class Term:
    id: str
    name: str = ""
    synonyms: list[str] = field(default_factory=list)
    parents: list[str] = field(default_factory=list)
    obsolete: bool = False
    replaced_by: str | None = None


class Ontology:
    def __init__(self, path):
        self.terms: dict[str, Term] = {}
        self.alt: dict[str, str] = {}
        self.version = ""
        cur, in_term = None, False
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.startswith("data-version:"):
                self.version = line.split(":", 1)[1].strip()
            if line.startswith("["):
                in_term, cur = line == "[Term]", None
                continue
            if not in_term or ":" not in line:
                continue
            key, val = (s.strip() for s in line.split(":", 1))
            if key == "id":
                cur = self.terms.setdefault(val, Term(val))
            elif cur is None:
                continue
            elif key == "name":
                cur.name = val
            elif key == "is_a":
                cur.parents.append(val.split("!")[0].strip())
            elif key == "alt_id":
                self.alt[val] = cur.id
            elif key == "is_obsolete":
                cur.obsolete = val == "true"
            elif key == "replaced_by":
                cur.replaced_by = val
            elif key == "synonym" and " EXACT" in val:
                cur.synonyms.append(val.split('"')[1])
        self.children = defaultdict(list)
        for t in self.terms.values():
            for p in t.parents:
                self.children[p].append(t.id)
        self.ancestors = lru_cache(maxsize=None)(self._up)
        self._by_name = None

    def _up(self, tid: str) -> frozenset[str]:
        out, stack = {tid}, [tid]
        while stack:
            t = self.terms.get(stack.pop())
            for p in t.parents if t else ():
                if p not in out:
                    out.add(p)
                    stack.append(p)
        return frozenset(out)

    def descendants(self, tid: str) -> set[str]:
        out, stack = {tid}, [tid]
        while stack:
            for c in self.children.get(stack.pop(), ()):
                if c not in out:
                    out.add(c)
                    stack.append(c)
        return out

    def resolve(self, tid: str | None) -> str | None:
        t = self.terms.get(self.alt.get(tid, tid))
        if t is None:
            return None
        if t.obsolete:
            return self.resolve(t.replaced_by) if t.replaced_by else None
        return t.id if t.id != ROOT and ROOT in self.ancestors(t.id) else None

    def lookup(self, text: str) -> str | None:
        if self._by_name is None:
            self._by_name = {}
            for t in self.terms.values():
                if not t.obsolete:
                    for n in [t.name, *t.synonyms]:
                        self._by_name.setdefault(n.lower(), t.id)
        text = text.strip()
        return self.resolve(text) if text.upper().startswith("HP:") else self.resolve(self._by_name.get(text.lower()))

    def name(self, tid: str) -> str:
        return self.terms[tid].name if tid in self.terms else tid


def parse_frequency(raw: str, series=(2.0, 0.5), default: float = 0.5) -> float:
    raw = (raw or "").strip()
    try:
        if raw in FREQ_TERMS:
            return FREQ_TERMS[raw]
        if raw.endswith("%"):
            return float(raw[:-1]) / 100
        if "/" in raw:
            n, m = (int(x) for x in raw.split("/"))
            a, mu = series
            return (n + a * mu) / (m + a)
    except ValueError:
        pass
    return default


@dataclass(frozen=True)
class Annotation:
    hpo_id: str
    freq: float
    refs: frozenset[str]
    negated: bool = False


class AnnotationDB:
    def __init__(self, hpoa_path, ont: Ontology, genes_path=None, series=(2.0, 0.5), prefixes=("OMIM",)):
        self.names: dict[str, str] = {}
        self.annos: dict[str, list[Annotation]] = defaultdict(list)
        self.ref_index: dict[str, set[str]] = defaultdict(set)
        self.gene_diseases: dict[str, set[str]] = defaultdict(set)
        self.disease_genes: dict[str, set[str]] = defaultdict(set)
        self.inherit: dict[str, set[str]] = defaultdict(set)
        self.version, lines = "", []
        for line in Path(hpoa_path).read_text(encoding="utf-8").splitlines(keepends=True):
            if line.startswith("#version:"):
                self.version = line.split(":", 1)[1].strip()
            elif not line.startswith("#"):
                lines.append(line)
        for row in csv.DictReader(lines, delimiter="\t"):
            did, hpo = row["database_id"], ont.resolve(row["hpo_id"])
            if did.split(":")[0] in prefixes and row["aspect"] == "I":
                self.inherit[did].add(hpo or row["hpo_id"])
            if did.split(":")[0] not in prefixes or row["aspect"] != "P" or hpo is None:
                continue
            refs = frozenset(r.strip() for r in row["reference"].split(";") if r.strip())
            neg = row["qualifier"].strip() == "NOT"
            self.names[did] = row["disease_name"]
            self.annos[did].append(Annotation(hpo, 0.0 if neg else parse_frequency(row["frequency"], series), refs, neg))
            for r in refs:
                self.ref_index[r].add(did)
        if genes_path and Path(genes_path).exists():
            for row in csv.DictReader(Path(genes_path).read_text(encoding="utf-8").splitlines(), delimiter="\t"):
                if row["disease_id"] in self.names:
                    self.gene_diseases[row["gene_symbol"]].add(row["disease_id"])
                    self.disease_genes[row["disease_id"]].add(row["gene_symbol"])

    def annotations(self, d: str, exclude: frozenset[str] = frozenset()) -> list[Annotation]:
        return [a for a in self.annos.get(d, []) if not a.refs or not a.refs <= exclude]
