#!/usr/bin/env python3
"""Split the English ICCPR text into articles, paragraphs, sub-paragraphs and items.

Source: A/RES/2200(XXI), annex, the UN printed text, OCR checked against the page images by two readers
(October 2026), in the Travaux project (`covenants_final_checked.json`), turned into the wording of the certified
true copy by 13 logged replacements (M1c, `CTC_VARIANTS`). Output: data/articles.json.

Layout of the source: a numbered paragraph starts at column 0 ("1. "), a lettered sub-paragraph at column 2
("(a) "), a roman item at column 4 ("(i) "). An article without numbered paragraphs is one unnumbered paragraph.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
# Set ICCPR_COVENANT_JSON to use another copy (Neon M1C-P3-08); the hash in data_manifest.json says which file it must be.
SOURCE = pathlib.Path(os.environ.get("ICCPR_COVENANT_JSON", "/Users/lszoszk/Desktop/AI/travaux/data/concordance/covenants_final_checked.json"))

# Parts of the Covenant (headings "PART I" ... "PART VI" of the text); checked against the certified true copy in
# ../l0_ctc/ (L0_REPORT.md, 10 December 2026).
PARTS = {1: range(1, 2), 2: range(2, 6), 3: range(6, 28), 4: range(28, 46), 5: range(46, 48), 6: range(48, 54)}

PARA = re.compile(r"^(\d+)\.\s*(.*)$")
SUB = re.compile(r"^  \(([a-z])\)\s*(.*)$")
ITEM = re.compile(r"^    \((i|ii|iii|iv|v|vi|vii)\)\s*(.*)$")


# Layout corrections (the words are not changed). Each is logged in data/articles.json.
LAYOUT_FIXES = [
    {
        "article": 41,
        "where": "paragraph 1 (h)",
        "problem": "items (i) and (ii) of sub-paragraph (h) are on one line, indented as a sub-paragraph",
        "fix": "split at ' (ii) ' and indent both as items of (h)",
        "old": "  (i) If a solution within the terms of sub-paragraph (e) is reached,",
    },
]


def apply_layout_fixes(n: int, text: str) -> str:
    for f in LAYOUT_FIXES:
        if f["article"] != n:
            continue
        lines = text.split("\n")
        hits = [i for i, l in enumerate(lines) if l.startswith(f["old"])]
        if len(hits) != 1:
            raise SystemExit(f"layout fix for article {n} no longer applies")
        i = hits[0]
        first, second = lines[i].strip().split(" (ii) ", 1)
        lines[i:i + 1] = ["    " + first, "    (ii) " + second]
        text = "\n".join(lines)
    return text


# M1c (10 December 2026): the base text is the certified true copy (CTC, UNTC Ch_IV_04.pdf, English pp. 3-27), the
# copy of the authentic text deposited under article 53. The source above is the A/RES/2200(XXI) print, which differs
# from the CTC in exactly these 13 places (../l0_ctc/L0_REPORT.md, adjudication_en.json: each checked in both page
# images). Each replacement is applied to the A/RES text and logged in data/articles.json, so the A/RES print stays
# recoverable as a variant layer. Numbers 12 and 13 are misprints of the CTC itself; they are kept as printed.
CTC_VARIANTS = [
    (27, "art. 27", "profess and practice", "profess and practise", "spelling", 15, 8),
    (29, "art. 29 (1)", "by the State Parties", "by the States Parties", "ares_misprint", 16, 8),
    (39, "art. 39 (2) (a)", "a quorum:", "a quorum;", "punctuation", 19, 9),
    (41, "art. 41 (1) (h) (ii)", "oral submisions", "oral submissions", "ares_misprint", 21, 9),
    (42, "art. 42 (1) (a)", "States Partes concerned", "States Parties concerned", "ares_misprint", 22, 9),
    (42, "art. 42 (1) (b)", "of the Commission, the members", "of the Commission the members", "punctuation", 22, 9),
    (42, "art. 42 (7)", "communication to the States Parties concerned:",
     "communication to the States Parties concerned.", "punctuation", 23, 9),
    (42, "art. 42 (7) (b)", "the solution reached;", "the solution reached.", "punctuation", 23, 10),
    (42, "art. 42 (7) (c)", "made by the States Parties concerned;", "made by the States Parties concerned.",
     "punctuation", 23, 10),
    (45, "art. 45", "United Nations, through", "United Nations through", "punctuation", 24, 10),
    (46, "art. 46", "dealt within the present", "dealt with in the present", "ares_misprint", 24, 10),
    (51, "art. 51 (1)", "file it with the Secretary-General", "file it with the Secretary General", "ctc_misprint", 26, 10),
    (51, "art. 51 (1)", "the United Nations. Any amendment", "the United Nations Any amendment", "ctc_misprint", 26, 10),
]


def apply_ctc_variants(n: int, text: str) -> str:
    for art, _, ares, ctc, *_ in CTC_VARIANTS:
        if art != n:
            continue
        if text.count(ares) != 1:
            raise SystemExit(f"CTC variant for article {n} no longer applies: {ares!r}")
        text = text.replace(ares, ctc)
    return text


def part_of(n: int) -> int:
    return next(p for p, r in PARTS.items() if n in r)


def parse_article(n: int, text: str) -> dict:
    paras: list[dict] = []
    for line in text.split("\n"):
        if not line.strip():
            continue
        if m := PARA.match(line):
            paras.append({"num": int(m.group(1)), "text": m.group(2), "subs": []})
        elif m := SUB.match(line):
            paras[-1]["subs"].append({"label": m.group(1), "text": m.group(2), "items": []})
        elif m := ITEM.match(line):
            paras[-1]["subs"][-1]["items"].append({"label": m.group(1), "text": m.group(2)})
        elif not paras:
            paras.append({"num": None, "text": line, "subs": []})
        else:
            raise SystemExit(f"article {n}: unparsed line {line[:60]!r}")
    nums = [p["num"] for p in paras]
    if nums != [None] and nums != list(range(1, len(nums) + 1)):
        raise SystemExit(f"article {n}: paragraph numbers {nums}")
    for p in paras:
        letters = [s["label"] for s in p["subs"]]
        if letters != [chr(ord("a") + i) for i in range(len(letters))]:
            raise SystemExit(f"article {n}({p['num']}): sub-paragraph letters {letters}")
    return {"num": n, "part": part_of(n), "paragraphs": paras}


def main() -> int:
    raw = SOURCE.read_bytes()
    doc = json.loads(raw)
    iccpr = doc["instruments"]["ICCPR"]
    if sorted(map(int, iccpr)) != list(range(1, 54)):
        raise SystemExit("expected articles 1-53")
    articles = [parse_article(n, apply_ctc_variants(n, apply_layout_fixes(n, iccpr[str(n)]))) for n in range(1, 54)]
    out = {
        "base_text": "certified true copy (UNTC Ch_IV_04.pdf, English pp. 3-27), sha256 086b88e8e4bd0899...; "
                     "obtained from the A/RES print below by the 13 replacements in ctc_variants",
        "ctc_pdf": "../sources/ctc/ICCPR_certified_true_copy_Ch_IV_04.pdf",
        "ctc_variants": [{"article": a, "where": w, "ares": r, "ctc": c, "kind": k, "ctc_page": cp, "ares_page": ap}
                         for a, w, r, c, k, cp, ap in CTC_VARIANTS],
        "source": doc["source"],
        "source_file": str(SOURCE),
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "layout_fixes": LAYOUT_FIXES,
        "articles": articles,
    }
    (ROOT / "data" / "articles.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    n_p = sum(len(a["paragraphs"]) for a in articles)
    n_s = sum(len(p["subs"]) for a in articles for p in a["paragraphs"])
    n_i = sum(len(s["items"]) for a in articles for p in a["paragraphs"] for s in p["subs"])
    print(f"53 articles, {n_p} paragraphs, {n_s} sub-paragraphs, {n_i} items")
    return 0


if __name__ == "__main__":
    sys.exit(main())
