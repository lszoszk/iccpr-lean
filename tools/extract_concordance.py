#!/usr/bin/env python3
"""Five-text concordance of the Covenant's structure (M1c, 10 December 2026).

Input: the blind structure readings of the French, Chinese, Russian and Spanish texts of the certified true copy
(../l0_ctc/readings/ml_<lang>_<A|B>.jsonl; method in ../l0_ctc/L0_REPORT.md). Each marker is turned into a kind and a
number by ../l0_ctc/tools/structure_ml.py. The two readers of each language must give the same sequence, page by page, or
the script stops. Output: data/concordance.json, which tools/generate_lean.py turns into ICCPR/Concordance.lean, where
each sequence is compared with the English structure in `covenant`.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
L0 = ROOT.parent / "l0_ctc"
spec = importlib.util.spec_from_file_location("structure_ml", L0 / "tools" / "structure_ml.py")
sm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sm)

KIND = {"PART": "part", "ART": "art", "P": "para", "S": "sub", "I": "item"}


def seq(path: pathlib.Path) -> list[list]:
    """[page, kind, number] for every marker (the page is kept so that A and B are compared page by page)."""
    ms = sm.read_markers(path)
    sm.fix_letter_runs(ms)
    if any(m["n"] is None for m in ms):
        raise SystemExit(f"{path.name}: unreadable marker")
    return [[m["page"], KIND[m["kind"]], m["n"]] for m in ms]


def main() -> int:
    out = {"note": "Structure markers of the four other authentic texts in the certified true copy, read blind by two "
                   "readers per language; the sequences of readers A and B are identical.", "languages": {}, "sources": {}}
    # The scoring code is run here, so it is pinned too (Neon's M1C-P3-02).
    out["sources"]["l0_ctc/tools/structure_ml.py"] = hashlib.sha256((L0 / "tools" / "structure_ml.py").read_bytes()).hexdigest()
    for lang in ("fr", "ru", "es", "zh"):
        a, b = (L0 / "readings" / f"ml_{lang}_{r}.jsonl" for r in "AB")
        sa, sb = seq(a), seq(b)
        if sa != sb:
            raise SystemExit(f"{lang}: readers A and B differ (page, kind or number)")
        out["languages"][lang] = {"pages": list(sm.PAGES[lang]), "markers": [[k, n] for _, k, n in sa]}
        for f in (a, b):
            out["sources"][f"l0_ctc/readings/{f.name}"] = hashlib.sha256(f.read_bytes()).hexdigest()
    (ROOT / "data" / "concordance.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print({k: len(v["markers"]) for k, v in out["languages"].items()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
