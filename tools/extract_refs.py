#!/usr/bin/env python3
"""Extract the Covenant's internal cross-references (article, paragraph, sub-paragraph) from data/articles.json.

Each reference keeps where it occurs (article, paragraph, sub-paragraph, item), the verbatim phrase and the target.
"this article" / "this part" without a paragraph are not references to another provision and are skipped.
Output: data/internal_refs.json. Every reference must also appear in REVIEWED (read by hand, 10 December 2026);
the script stops if the extraction and the hand-read list differ, in either direction.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

# Hand-read list: (where, target). where = "art(para)(sub)(item)", target = "art(para)(sub)".
# The first version (10 December 2026) differed from the extraction in 6 places: 34(1)->29, 42(1)(a)->41,
# 42(2)->41, 42(5)->36, 48(3)->48(1) and 52(a)->48 only. Reading the paragraphs settled all 6 in favour of the
# extraction; the list below is the corrected reading.
# Not covered (anaphora, no article or paragraph number): 12(3) "above-mentioned rights", 32(2) "the preceding
# articles of this part", 34(3) "that article" (= article 33, already listed), 8(3)(c) "this paragraph".
REVIEWED = {
    ("4(2)", "6"), ("4(2)", "7"), ("4(2)", "8(1)"), ("4(2)", "8(2)"), ("4(2)", "11"), ("4(2)", "15"),
    ("4(2)", "16"), ("4(2)", "18"),
    ("8(3)(b)", "8(3)(a)"), ("8(3)(c)(i)", "8(3)(b)"),
    ("19(3)", "19(2)"),
    ("25", "2"),
    ("29(1)", "28"),
    ("30(2)", "34"),
    ("32(1)", "30(4)"),
    ("34(1)", "33"), ("34(1)", "29"), ("34(3)", "33"),
    ("40(5)", "40(4)"),
    ("41(1)(e)", "41(1)(c)"), ("41(1)(f)", "41(1)(b)"), ("41(1)(g)", "41(1)(b)"), ("41(1)(h)", "41(1)(b)"),
    ("41(1)(h)(i)", "41(1)(e)"), ("41(1)(h)(ii)", "41(1)(e)"),
    ("41(2)", "41(1)"),
    ("42(1)(a)", "41"), ("42(2)", "41"),
    ("42(5)", "36"),
    ("42(7)(c)", "42(7)(b)"), ("42(7)(d)", "42(7)(c)"),
    ("42(8)", "41"),
    ("42(10)", "42(9)"),
    ("43", "42"),
    ("48(3)", "48(1)"),
    ("52", "48(5)"), ("52", "48(1)"), ("52(a)", "48"), ("52(b)", "49"), ("52(b)", "51"),
    ("53(2)", "48"),
}

LIST_ITEM = r"\d+(?: \(paragraphs? \d+(?: and \d+)?\))?"
ARTICLES = re.compile(rf"\barticles? ((?:{LIST_ITEM})(?:(?:, | and ){LIST_ITEM})*)(?:, paragraph (\d+))?", re.I)
PARA_OF_THIS = re.compile(r"\bparagraph (\d+)(?: \(([a-z])\))? of this article", re.I)
PARA_OF_SAME = re.compile(r"\bparagraph (\d+) of the same article", re.I)
PARA_LETTER = re.compile(r"(?<!sub-)\bparagraph (\d+) \(([a-z])\)(?! of this article)", re.I)
SUBPARA = re.compile(r"\bsub-paragraph \(([a-z])\)", re.I)


def units(a: dict):
    n = a["num"]
    for p in a["paragraphs"]:
        pw = f"{n}" if p["num"] is None else f"{n}({p['num']})"
        yield pw, p["num"], None, p["text"]
        for s in p["subs"]:
            yield f"{pw}({s['label']})", p["num"], s["label"], s["text"]
            for i in s["items"]:
                yield f"{pw}({s['label']})({i['label']})", p["num"], s["label"], i["text"]


def fmt(art: int, para: int | None = None, sub: str | None = None) -> str:
    return f"{art}" + (f"({para})" if para else "") + (f"({sub})" if sub else "")


def extract(a: dict) -> list[dict]:
    n = a["num"]
    refs = []
    last_article = None
    for where, para, sub, text in units(a):
        def add(target, phrase, kind):
            refs.append({"where": where, "target": target, "phrase": phrase, "kind": kind})
        for m in ARTICLES.finditer(text):
            items = re.findall(LIST_ITEM, m.group(1))
            for it in items:
                num = int(re.match(r"\d+", it).group())
                paras = re.findall(r"\d+", it)[1:]
                last_article = num
                if paras:
                    for pp in paras:
                        add(fmt(num, int(pp)), m.group(0), "article-list")
                elif m.group(2) and len(items) == 1:
                    add(fmt(num, int(m.group(2))), m.group(0), "article-paragraph")
                else:
                    add(fmt(num), m.group(0), "article")
        for m in PARA_OF_THIS.finditer(text):
            add(fmt(n, int(m.group(1)), m.group(2)), m.group(0), "paragraph-of-this-article")
        for m in PARA_OF_SAME.finditer(text):
            add(fmt(last_article, int(m.group(1))), m.group(0), "paragraph-of-same-article")
        for m in PARA_LETTER.finditer(text):
            add(fmt(n, int(m.group(1)), m.group(2)), m.group(0), "paragraph-letter")
        for m in SUBPARA.finditer(text):
            add(fmt(n, para, m.group(1)), m.group(0), "sub-paragraph")
    return refs


def main() -> int:
    arts = json.loads((ROOT / "data" / "articles.json").read_text())["articles"]
    refs = [r for a in arts for r in extract(a)]
    got = {(r["where"], r["target"]) for r in refs}
    if got != REVIEWED:
        print("extracted, not in the hand-read list:", sorted(got - REVIEWED))
        print("hand-read, not extracted:", sorted(REVIEWED - got))
        raise SystemExit("internal references: extraction and hand-read list differ")
    (ROOT / "data" / "internal_refs.json").write_text(json.dumps(refs, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(refs)} internal references ({len(got)} distinct), match the hand-read list")
    return 0


if __name__ == "__main__":
    sys.exit(main())
