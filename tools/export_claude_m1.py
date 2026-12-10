#!/usr/bin/env python3
"""Write ../claude_export_m1/claude_export.jsonl: Claude's records for every task in ../packet_m1/tasks.jsonl.

Where each field comes from (also written into every record's `note`):
  - article_structure: the Lean M1 text tree (data/articles.json -> ICCPR/Text.lean). `corrigenda_applied` is [] (the
    source names none). `source_page_range` is the article's line span in the packet's rendering.
  - internal_ref: the Lean M1 references (data/internal_refs.json -> ICCPR/References.lean). `ref_kind` is Claude's
    classification by article (not encoded in Lean): 4 non-derogable list; 8 and 25 scope or saving clause;
    19 limitation; 28-53 procedural; no reference -> other.
  - derogation_cn: `cn_symbol`, `state_party` and `notification_date` from the Lean M1 register
    (data/derogations.json -> ICCPR/Register/). The other fields are not encoded in M1: they come from a blind
    Claude reading of the packet (reading_cn_part1.jsonl, reading_cn_part2.jsonl, Sonnet, 10 December 2026).

Also writes model_vs_reading.json: where the blind reading disagrees with the Lean register on the three encoded
fields, and derogated provisions the reading found that the register does not name.
"""

from __future__ import annotations

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROJECT = ROOT.parent
PACKET = PROJECT / "packet_m1"
EXPORT = PROJECT / "claude_export_m1"
DATA = ROOT / "data"
SRC = PACKET / "PRIMARY_SOURCES"


def ref_kind(article: int, has_refs: bool) -> str:
    if not has_refs:
        return "other"
    if article == 4:
        return "non_derogable_list"
    if article in (8, 25):
        return "scope_or_saving_clause"
    if article == 19:
        return "limitation_crossref"
    if article >= 28:
        return "procedural_crossref"
    return "other"


def partial_date(iso: str | None) -> dict:
    if not iso:
        return {"kind": "not_stated"}
    y, m, d = (int(x) for x in iso.split("-"))
    return {"kind": "ymd", "year": y, "month": m, "day": d}


def date_evidence(rel: str) -> list[dict]:
    """Quote the passage the register's date comes from: the first 'effected on' / 'originally received on'."""
    raw = (SRC / rel).read_text(encoding="utf-8")
    m = re.search(r"(?:effected|originally\s+received)\s+on\s+\d{1,2}(?:st|nd|rd|th)?\s+[A-Z][a-z]+\s+\d{4}", raw)
    if not m:
        return []
    first = raw.count("\n", 0, m.start()) + 1
    last = raw.count("\n", 0, m.end()) + 1
    return [{"source_pin": f"{rel}:L{first}-L{last}", "verbatim_quote": m.group(0)}]


def main() -> None:
    tasks = [json.loads(x) for x in (PACKET / "tasks.jsonl").read_text().splitlines() if x.strip()]
    sampling = json.loads((EXPORT / "sampling.json").read_text())
    spans = sampling["article_line_spans"]
    arts = {a["num"]: a for a in json.loads((DATA / "articles.json").read_text())["articles"]}
    refs = json.loads((DATA / "internal_refs.json").read_text())
    der = json.loads((DATA / "derogations.json").read_text())
    cns = {c["cn"]: c for c in der["cn_notices"]}
    reading = {}
    for part in ("reading_cn_part1.jsonl", "reading_cn_part2.jsonl"):
        for line in (EXPORT / part).read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                reading[r["item_id"]] = r

    out, report = [], {"encoded_field_disagreements": [], "derogated_not_named_by_register": []}
    for t in tasks:
        iid, tt = t["item_id"], t["task_type"]
        if tt == "article_structure":
            n = t["metadata"]["article"]
            paras = arts[n]["paragraphs"]
            span = spans[str(n)]
            out.append({
                "item_id": iid, "task_type": tt, "dedup_key": f"art:{n}:en",
                "data": {
                    "article": n, "language": "en",
                    "paragraph_count": sum(1 for p in paras if p["num"] is not None),
                    "subparagraph_counts": {("unnumbered" if p["num"] is None else str(p["num"])): len(p["subs"])
                                            for p in paras},
                    "has_unnumbered_intro": any(p["num"] is None for p in paras),
                    "corrigenda_applied": [],
                    "source_page_range": span,
                },
                "evidence": [{"source_pin": f"iccpr_en.txt:{span}", "verbatim_quote": f"Article {n}"}],
                "confidence": "high",
                "note": "Lean M1 text tree (ICCPR/Text.lean); source_page_range is the line span in iccpr_en.txt.",
            })
        elif tt == "internal_ref":
            n = t["metadata"]["article"]
            mine = [r for r in refs if int(re.match(r"\d+", r["where"]).group(0)) == n]
            span = spans[str(n)]
            phrases = sorted({r["phrase"] for r in mine})
            out.append({
                "item_id": iid, "task_type": tt, "dedup_key": f"ref:{n}",
                "data": {
                    "source_article": n, "source_paragraph": None,
                    "target_refs": sorted({f"{r['where']}>{r['target']}" for r in mine}),
                    "ref_kind": ref_kind(n, bool(mine)),
                },
                "evidence": [{"source_pin": f"iccpr_en.txt:{span}", "verbatim_quote": ph} for ph in phrases]
                            or [{"source_pin": f"iccpr_en.txt:{span}", "verbatim_quote": f"Article {n}"}],
                "confidence": "high",
                "note": "target_refs: Lean M1 references (ICCPR/References.lean). ref_kind: Claude's classification "
                        "by article, not encoded in Lean.",
            })
        else:
            r = reading[iid]
            rel = t["source_files"][0]
            sym = pathlib.Path(rel).stem
            c = cns[sym]
            model = {"cn_symbol": c["cn"], "state_party": c["state_header"] or "",
                     "notification_date": partial_date(c["date"])}
            data = dict(r["data"])
            for k, v in model.items():
                if data.get(k) != v:
                    report["encoded_field_disagreements"].append({"item_id": iid, "cn": sym, "field": k,
                                                                  "register": v, "reading": data.get(k)})
                data[k] = v
            named = {(a, p) for a, p in c["provisions"]}
            named_articles = {a for a, _ in named}
            for prov in data.get("articles_derogated", []):
                m = re.match(r"(\d+)(?:\((\d+)\))?", prov)
                a, p = int(m.group(1)), int(m.group(2) or 0)
                if a not in named_articles or (p and (a, p) not in named and (a, 0) not in named):
                    report["derogated_not_named_by_register"].append({"item_id": iid, "cn": sym, "provision": prov,
                                                                      "register_names": sorted(named)})
            ev = list(r["evidence"])
            if c["date"]:
                ev += [e for e in date_evidence(rel) if e not in ev]
            out.append({
                "item_id": iid, "task_type": tt, "dedup_key": f"cn:{sym}",
                "data": data, "evidence": ev, "confidence": r.get("confidence", "medium"),
                "note": ("cn_symbol, state_party, notification_date: Lean M1 register. Other fields: blind Claude "
                         "reading (not encoded in M1). " + (r.get("note") or "")).strip(),
            })
    (EXPORT / "claude_export.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out))
    (EXPORT / "model_vs_reading.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    print(f"claude_export.jsonl: {len(out)} records; encoded-field disagreements "
          f"{len(report['encoded_field_disagreements'])}; derogated but not named by register "
          f"{len(report['derogated_not_named_by_register'])}")


if __name__ == "__main__":
    main()
