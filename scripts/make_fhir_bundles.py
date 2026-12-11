"""Write the published examples as FHIR R4 bundles (examples/fhir/), and optionally load them into a FHIR server."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from onco import ehr  # noqa: E402


def hpo_names(obo: Path) -> dict:
    names, cur = {}, None
    for line in obo.read_text().splitlines():
        if line.startswith("id: "):
            cur = line[4:].strip()
        elif line.startswith("name: ") and cur:
            names[cur] = line[6:].strip()
    return names


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--examples", default=str(ROOT / "examples/published"))
    p.add_argument("--out", default=str(ROOT / "examples/fhir"))
    p.add_argument("--store", default=str(ROOT / "data/phenopacket-store"), help="for age and sex of each patient")
    p.add_argument("--load", metavar="FHIR_BASE", help="POST each bundle to this FHIR server, e.g. http://localhost:8080/fhir")
    a = p.parse_args()
    names, out = hpo_names(ROOT / "data/kb/hp.obo"), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for ex in sorted(Path(a.examples).glob("*.json")):
        b = ehr.to_bundle(ex, names, Path(a.store) if Path(a.store).exists() else None)
        (out / ex.name).write_text(json.dumps(b, indent=1) + "\n")
        kinds = [e["resource"]["resourceType"] for e in b["entry"]]
        print(f"{ex.name}: " + ", ".join(f"{k} {kinds.count(k)}" for k in dict.fromkeys(kinds)))
        if a.load:
            from hoofbeats.fhir import fetch
            status, _, body = fetch("POST", a.load.rstrip("/"), {"Content-Type": "application/fhir+json",
                                                                 "Accept": "application/fhir+json"},
                                    json.dumps(b).encode())
            print(f"  loaded: HTTP {status}" + ("" if status < 400 else f" {body[:300]!r}"))


if __name__ == "__main__":
    main()
