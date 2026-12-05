from __future__ import annotations

from collections import defaultdict

import numpy as np
from scipy import sparse

from .ranker import Case, LRRanker


def information_content(r: LRRanker) -> np.ndarray:
    share = np.asarray((r.M > 0).sum(axis=1)).ravel() / len(r.diseases)
    return -np.log(np.maximum(share, 1 / len(r.diseases)))


def closure(r: LRRanker, terms) -> list[int]:
    up = set().union(*(r.ont.ancestors(t) for t in terms)) if terms else set()
    return sorted(r.t_index[u] for u in up if u in r.t_index)


class ProfileMatcher:
    def __init__(self, r: LRRanker):
        self.r, self.ic = r, information_content(r)
        self.B = (r.M > 0).astype(float).tocsr()
        self.total = np.asarray(self.B.T @ self.ic).ravel()

    def scores(self, c: Case, exclude: frozenset[str] = frozenset()) -> np.ndarray:
        r, q = self.r, closure(self.r, self.r.terms(c))
        if not q:
            return np.zeros(len(r.diseases))
        mine, Q = self.ic[q].sum(), set(q)
        shared = np.asarray(self.B[q].T @ self.ic[q]).ravel()
        s = shared / np.maximum(self.total + mine - shared, 1e-12)
        for d in {d for ref in exclude for d in r.db.ref_index.get(ref, ())}:
            rows = {r.t_index[u] for u, f in r.implied(d, exclude)[0].items() if f > 0 and u in r.t_index}
            both = sum(self.ic[i] for i in rows & Q)
            s[r.d_index[d]] = both / max(sum(self.ic[i] for i in rows) + mine - both, 1e-12)
        return s


class CaseLibrary:
    def __init__(self, r: LRRanker, cases: list[Case]):
        self.r, self.cases, self.ic = r, cases, information_content(r)
        self.terms = [frozenset(r.terms(c)) for c in cases]
        rows, cols, pc, pd = [], [], [], []
        self.by_paper, self.by_terms, self.by_id = defaultdict(list), defaultdict(list), defaultdict(list)
        for i, c in enumerate(cases):
            idx = closure(r, self.terms[i])
            rows += [i] * len(idx)
            cols += idx
            for d in c.truth:
                if d in r.d_index:
                    pc.append(i)
                    pd.append(r.d_index[d])
            for p in c.papers:
                self.by_paper[p].append(i)
            self.by_terms[self.terms[i]].append(i)
            self.by_id[c.case_id].append(i)
        self.X = sparse.csc_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(cases), len(self.ic)))
        self.total = np.asarray(self.X @ self.ic).ravel()
        self.pair_case, self.pair_disease = np.array(pc, int), np.array(pd, int)

    def allowed(self, c: Case) -> np.ndarray:
        ok = np.ones(len(self.cases), bool)
        for i in (self.by_terms.get(frozenset(self.r.terms(c)), []) + self.by_id.get(c.case_id, [])
                  + [i for p in c.papers for i in self.by_paper.get(p, [])]):
            ok[i] = False
        return ok

    def similarity(self, c: Case) -> np.ndarray:
        q = closure(self.r, self.r.terms(c))
        if not q:
            return np.zeros(len(self.cases))
        shared = np.asarray(self.X[:, q] @ self.ic[q]).ravel()
        return shared / np.maximum(self.total + self.ic[q].sum() - shared, 1e-12)

    def disease_scores(self, c: Case) -> np.ndarray:
        best, sim = np.zeros(len(self.r.diseases)), self.similarity(c)
        use = self.allowed(c)[self.pair_case]
        np.maximum.at(best, self.pair_disease[use], sim[self.pair_case[use]])
        return best

    def nearest(self, c: Case) -> dict[int, dict]:
        sim, ok, best = self.similarity(c), self.allowed(c), {}
        for i, d in zip(self.pair_case, self.pair_disease):
            if ok[i] and sim[i] > 0 and (d not in best or sim[i] > sim[best[d]]):
                best[d] = i
        mine = set(self.r.terms(c))
        return {d: {"case_id": self.cases[i].case_id, "papers": self.cases[i].papers, "similarity": float(sim[i]),
                    "shared": [self.r.ont.name(t) for t in sorted(self.terms[i] & mine)]} for d, i in best.items()}
