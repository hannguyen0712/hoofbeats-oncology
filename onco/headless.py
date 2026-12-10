"""The demo app's own functions without its page (for scripts and checks): imports, constants and function
definitions of streamlit_app.py, nothing that draws."""
import ast
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_app() -> dict:
    src = (ROOT / "streamlit_app.py").read_text(encoding="utf-8")
    tree = ast.parse(src)

    def draws(node):
        return any(isinstance(x, ast.Call) and getattr(getattr(x.func, "value", None), "id", "") == "st"
                   for x in ast.walk(node))
    keep = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef))
            or (isinstance(n, ast.Assign) and not draws(n))]
    g = {"__name__": "app_headless", "__file__": str(ROOT / "streamlit_app.py")}
    exec(compile(ast.Module(body=keep, type_ignores=[]), "streamlit_app.py", "exec"), g)
    return g


def example_spec(path: str) -> dict:
    """The spec the app builds when an example is loaded and analysed unchanged."""
    import json
    c = json.loads((ROOT / path).read_text(encoding="utf-8"))
    lit = lambda v: ast.literal_eval(v) if isinstance(v, str) and v[:1] in "[{" else v
    terms = lit(c.get("hpo_terms", []))
    return {"case_id": c.get("case_id", ""), "age": c.get("age"), "sex": c.get("sex") if c.get("sex") in ("female", "male") else "",
            "note": c.get("note_text", ""), "present": [t["id"] for t in terms if t.get("status", "present") == "present"],
            "absent": [t["id"] for t in terms if t.get("status") == "absent"], "family_terms": [], "genes": [],
            "family": [], "truth": lit(c.get("truth", [])), "papers": lit(c.get("source_pmids", [])), "dropped": []}
