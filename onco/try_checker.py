"""'Try to break it': planted mistakes for a checked sentence, and the check result in plain words (demo app)."""
import re

from . import part4

KINDS = {
    "V1": "Citation problem",
    "V2": "The patient's finding is misstated",
    "V3": "The sentence does not match the finding of its evidence",
    "V4": "A number that is not in the cited evidence",
    "V5": "Evidence used in the wrong section",
    "V6": "Claims more than the evidence",
    "V7": "Cites the patient's own paper",
    "V8": "A gene that is not linked to this disease",
}


def readable(reason: str) -> str:
    """'V4: 77% is not a cited frequency' -> 'A number that is not in the cited evidence: 77% is not a cited frequency'"""
    code, _, detail = reason.partition(":")
    kind, detail = KINDS.get(code.strip(), "Removed"), detail.strip()
    if detail.lower().startswith(kind.lower()):
        return f"{kind} {detail[len(kind):].strip()}".strip()
    return f"{kind}: {detail}" if detail else kind


def mistakes(s: str, pack: dict, disease: str, other: str | None) -> dict:
    """The sentence with one planted mistake of each kind that applies to it."""
    out = {}
    m = re.search(r"(\d+)%", s)
    if m:
        n = int(m.group(1))
        out["Change the number"] = s[:m.start(1)] + str(n + 23 if n < 70 else n - 31) + s[m.end(1):]
    if " shows " in s:
        out["Say it is certain"] = s.replace(" shows ", " definitely shows ", 1)
    else:
        out["Say it is certain"] = "This confirms the diagnosis: " + s[:1].lower() + s[1:]
    cited = part4.cites(s)
    k_cited = [i for i in cited if i.startswith("K")]
    spare = [i for i in pack if i.startswith("K") and i not in cited]
    if k_cited and spare:
        out["Cite a different evidence item"] = re.sub(r"\b" + k_cited[0] + r"\b", spare[0], s, count=1)
    if other:
        out["Name another syndrome"] = (s.replace(disease, other, 1) if disease in s
                                        else f"As in {other}, " + s[:1].lower() + s[1:])
    m = re.search(r"in ~?(\d+)% of (cases|patients)", s)
    if m:
        out["Call the frequency a lifetime risk"] = s[:m.start()] + f"with a ~{m.group(1)}% lifetime risk" + s[m.end():]
    return out
