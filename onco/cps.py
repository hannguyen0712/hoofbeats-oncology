from __future__ import annotations

import re
from collections import defaultdict

import numpy as np

CPS_GENES = frozenset("""
AIP AKT1 ALK ANKRD26 APC ATM AXIN2 BAP1 BLM BMPR1A BRCA1 BRCA2 BRIP1 CBL CDC73 CDH1 CDK4 CDKN1B CDKN1C CDKN2A CEBPA
CHEK1 CHEK2 CTC1 CTNNA1 DDB2 DDX41 DICER1 DIS3L2 DKC1 EGLN1 ELANE EPAS1 EPCAM ERCC2 ERCC3 ERCC4 ERCC5 ETV6 EXT1 EXT2
FANCA FANCB FANCC FANCD2 FANCE FANCF FANCG FANCI FANCL FANCM FH FLCN GATA2 GNAS GPC3 GPR101 GREM1 HAX1 HNF1A HOXB13
HRAS IKZF1 JAK2 KIF1B KIT KRAS LIG4 LZTR1 MAX MBD4 MDH2 MEN1 MITF MLH1 MPL MSH2 MSH3 MSH6 MUTYH NBN NF1 NF2 NRAS NTHL1
PALB2 PAX5 PDGFRA PHOX2B PIK3CA PMS2 POLD1 POLE POLH POT1 PRKAR1A PTCH1 PTCH2 PTEN PTPN11 RAD51C RAD51D RB1 RECQL4
REST RET RTEL1 RUNX1 SAMD9 SAMD9L SBDS SDHA SDHAF2 SDHB SDHC SDHD SLC25A11 SMAD4 SMARCA4 SMARCB1 SMARCE1 SRP72 STK11
SUFU TERC TERF2IP TERT TINF2 TMEM127 TP53 TRIM37 TRIP13 TSC1 TSC2 VHL WRN WT1 XPA XPC
""".split())
NAME = re.compile(r"cancer|tumou?r|neoplas|polyposis|carcinoma|leuk(a)?emia|lymphoma|sarcoma|blastoma|paraganglioma|"
                  r"pheochromocytoma|hamartoma|glioma|melanoma|myelodysplastic", re.I)
ALWAYS = re.compile(r"fanconi anemia", re.I)
SUFFIX = re.compile(r"(?:[\s,]+(?:complementation group|type|group)?\s*(?:[0-9]+[a-z]?|[ivx]+[ab]?|[a-z][0-9]?)|-[0-9]+[a-z]?)$", re.I)
NEOPLASM = "HP:0002664"
LFS_ENTRIES = re.compile(r"^adrenocortical carcinoma, pediatric|^papilloma of choroid plexus|^glioma susceptibility 1$", re.I)
FLAG = 0.014


class CPS:
    def __init__(self, r):
        self.r = r
        self.neoplasm = frozenset(r.ont.descendants(NEOPLASM))
        names = r.db.names
        self.diseases = frozenset(d for d in r.diseases if ALWAYS.search(names[d]) or (
            any(a.hpo_id in self.neoplasm for a in r.db.annotations(d))
            and (r.db.disease_genes.get(d, set()) & CPS_GENES or NAME.search(names[d]))))
        self.mask = np.array([d in self.diseases for d in r.diseases])
        self.family_of = {d: "li-fraumeni syndrome" if r.db.disease_genes.get(d) == {"TP53"} and LFS_ENTRIES.search(names[d])
                          else family(names[d]) for d in self.diseases}
        self.members = defaultdict(list)
        for d, f in self.family_of.items():
            self.members[f].append(d)

    def genes(self, d: str) -> set[str]:
        g = self.r.db.disease_genes.get(d, set())
        return (g & CPS_GENES) or set(g)

    def tumours(self, c) -> list[str]:
        return [t for t in self.r.terms(c) if t in self.neoplasm]

    def share(self, probs) -> float:
        return float(probs[self.mask].sum())

    def panel(self, order: list[str], k: int = 10, families: bool = True) -> list[str]:
        top = [d for d in order[:k] if d in self.diseases]
        if families:
            top = {m for d in top for m in self.members[self.family_of[d]]}
        return sorted(set().union(*(self.genes(d) for d in top)))

    def grouped(self, order: list[str]) -> list[dict]:
        out, at = [], {}
        for d in order:
            if d not in self.diseases:
                continue
            f = self.family_of[d]
            if f not in at:
                at[f] = len(out)
                out.append({"family": f, "members": []})
            out[at[f]]["members"].append(d)
        return out

    def label(self, members: list[str]) -> str:
        names = self.r.db.names
        d = next((m for m in members if family(names[m]) == self.family_of[m]), members[0])
        base = names[d].split(";")[0].strip()
        while (m := SUFFIX.search(base)) and len(base) - len(m.group(0)) >= 6:
            base = base[: m.start()].rstrip(" ,")
        return base[:1].upper() + base[1:]

    def family_rank(self, order: list[str], truth) -> int | None:
        want = {self.family_of[d] for d in truth if d in self.diseases}
        return next((i for i, g in enumerate(self.grouped(order), 1) if g["family"] in want), None) if want else None

    def spectrum(self, d: str, c, exclude=frozenset(), n: int = 6) -> list[dict]:
        has, absent = set(self.tumours(c)), set(self.r.terms(c, absent=True))
        rows = sorted(((a.hpo_id, a.freq) for a in self.r.db.annotations(d, exclude)
                       if a.hpo_id in self.neoplasm and not a.negated), key=lambda x: -x[1])
        return [{"term": self.r.ont.name(t), "present": t in has, "absent": t in absent} for t, _ in rows[:n]]


def family(name: str) -> str:
    base = name.split(";")[0].strip().lower()
    while (m := SUFFIX.search(base)) and len(base) - len(m.group(0)) >= 6:
        base = base[: m.start()].rstrip(" ,")
    return base
