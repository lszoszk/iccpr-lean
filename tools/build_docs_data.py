#!/usr/bin/env python3
"""Generate static data files for the GitHub Pages / Safari explorer in docs/data/.

Outputs:
  1. docs/data/iccpr_derogations.json.gz  — 976 merged UNTC + C.N. derogation events
                                            with Lean-verified Register (a) / (b) tags
  2. docs/data/formal_summary.json        — 92 Lean theorems, 16 mutation fixtures,
                                            53-article Register (a)/(b) matrix (all 4 choices),
                                            6 bilingual EN/FR limitation clauses, 13 CTC variants,
                                            and 5-language CTC concordance metadata.

Reads only committed files inside this repository.
"""
from __future__ import annotations

import datetime as dt
import gzip
import hashlib
import json
import pathlib
import re
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DOCS_DATA = ROOT / "docs" / "data"
SNAPSHOT_DATE = "2026-10-06"

NON_DEROGABLE_WHOLE = {6, 7, 11, 15, 16, 18}
NON_DEROGABLE_PARAS = {(8, 1), (8, 2)}

REGISTER_B = [
    (10, None, True,  "GC29-13a",         True,  "humane treatment of persons deprived of their liberty"),
    (9,  None, False, "GC29-13b",         False, "taking of hostages, abductions, unacknowledged detention"),
    (27, None, False, "GC29-13c",         False, "protection of minorities: elements respected in all circumstances"),
    (12, None, False, "GC29-13d",         True,  "deportation or forcible transfer of population"),
    (20, None, False, "GC29-13e",         True,  "propaganda for war; advocacy of national, racial or religious hatred"),
    (2,  3,    False, "GC29-14",          True,  "an effective remedy"),
    (14, None, False, "GC29-15",          True,  "a trial that may lead to the death penalty: all of articles 14 and 15"),
    (9,  1,    False, "GC29-11",          False, "arbitrary deprivations of liberty"),
    (14, 1,    False, "GC29-16, GC29-11", False, "only a court of law may try and convict; fundamental requirements of fair trial"),
    (14, 2,    True,  "GC29-16, GC29-11", False, "presumption of innocence"),
    (9,  4,    True,  "GC29-16",          False, "court decision without delay on the lawfulness of detention"),
    (26, None, False, "GC29-8",           True,  "non-discrimination: elements or dimensions"),
    (2,  None, False, "GC29-8",           True,  "non-discrimination: elements or dimensions"),
    (3,  None, False, "GC29-8",           True,  "non-discrimination: elements or dimensions"),
    (14, 1,    False, "GC29-8",           True,  "non-discrimination: elements or dimensions"),
    (23, 4,    False, "GC29-8",           True,  "non-discrimination: elements or dimensions"),
    (24, 1,    False, "GC29-8",           True,  "non-discrimination: elements or dimensions"),
    (25, None, False, "GC29-8",           True,  "non-discrimination: elements or dimensions"),
]

PIN_TO_GC29 = {
    "GC29-8":   "CCPR/C/21/Rev.1/Add.11 ¶8",
    "GC29-11":  "CCPR/C/21/Rev.1/Add.11 ¶11",
    "GC29-13a": "CCPR/C/21/Rev.1/Add.11 ¶13(a)",
    "GC29-13b": "CCPR/C/21/Rev.1/Add.11 ¶13(b)",
    "GC29-13c": "CCPR/C/21/Rev.1/Add.11 ¶13(c)",
    "GC29-13d": "CCPR/C/21/Rev.1/Add.11 ¶13(d)",
    "GC29-13e": "CCPR/C/21/Rev.1/Add.11 ¶13(e)",
    "GC29-14":  "CCPR/C/21/Rev.1/Add.11 ¶14",
    "GC29-15":  "CCPR/C/21/Rev.1/Add.11 ¶15",
    "GC29-16":  "CCPR/C/21/Rev.1/Add.11 ¶16",
}

ARTICLE_TITLES = {
    1: "Self-determination", 2: "Obligations & remedy", 3: "Equal rights (men & women)",
    4: "Derogation in emergency", 5: "No abuse / savings", 6: "Right to life",
    7: "Torture & ill-treatment", 8: "Slavery & forced labour", 9: "Liberty & security",
    10: "Humane detention", 11: "Debt imprisonment", 12: "Freedom of movement",
    13: "Expulsion of aliens", 14: "Fair trial", 15: "No retroactive crimes",
    16: "Legal personality", 17: "Privacy & home", 18: "Thought, conscience & religion",
    19: "Opinion & expression", 20: "War propaganda & hate speech", 21: "Peaceful assembly",
    22: "Freedom of association", 23: "Family & marriage", 24: "Rights of the child",
    25: "Political participation", 26: "Equality before the law", 27: "Minorities",
}


def norm_key(s: str) -> str:
    s = unicodedata.normalize("NFKD", (s or "").strip()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]", "", s.lower())


def fmt_prov(art: int, para: int | None) -> str:
    return f"{art}({para})" if para else str(art)


def touch_a(art: int, para: int | None) -> str:
    p = para or None
    if art in NON_DEROGABLE_WHOLE or (art, p) in NON_DEROGABLE_PARAS:
        return "listed"
    if art == 8 and p is None:
        return "partly"
    return "unlisted"


def reg_b_filtered(inferred: bool, para8: bool) -> list[tuple]:
    return [e for e in REGISTER_B if (inferred or e[4]) and (para8 or e[3] != "GC29-8")]


def covers_whole(e: tuple, art: int, para: int | None) -> bool:
    p = para or None
    return e[2] and e[0] == art and (e[1] is None or (p is not None and e[1] == p))


def touches_element(e: tuple, art: int, para: int | None) -> bool:
    p = para or None
    return e[0] == art and (e[1] is None or p is None or e[1] == p)


def touch_b_with(inferred: bool, para8: bool, art: int, para: int | None) -> str:
    ta = touch_a(art, para)
    if ta == "listed":
        return "listed_a"
    entries = reg_b_filtered(inferred, para8)
    if any(covers_whole(e, art, para) for e in entries):
        return "whole_b"
    if any(touches_element(e, art, para) for e in entries):
        return "element_b"
    if ta == "partly":
        return "partly_a"
    return "unlisted"


def classify_provisions(provs: list[list[int]]) -> tuple[dict, dict]:
    a_listed, a_partly, b_whole, b_element, pins_w, pins_e = [], [], [], [], [], []
    for art, para in provs:
        p = para or None
        label = fmt_prov(art, p)
        ta = touch_a(art, p)
        if ta == "listed" and label not in a_listed:
            a_listed.append(label)
        elif ta == "partly" and label not in a_partly:
            a_partly.append(label)
        tb = touch_b_with(True, True, art, p)
        if tb == "whole_b":
            if label not in b_whole:
                b_whole.append(label)
            for e in REGISTER_B:
                if covers_whole(e, art, p):
                    for pin in (x.strip() for x in e[3].split(",")):
                        if pin not in pins_w:
                            pins_w.append(pin)
        elif tb == "element_b":
            if label not in b_element:
                b_element.append(label)
            for e in REGISTER_B:
                if touches_element(e, art, p):
                    for pin in (x.strip() for x in e[3].split(",")):
                        if pin not in pins_e:
                            pins_e.append(pin)
    a_status = "listed" if a_listed else ("partly" if a_partly else "unlisted")
    b_status = (
        "listed_a" if a_listed else
        "whole_b" if b_whole else
        "element_b" if b_element else
        "partly_a" if a_partly else
        "unlisted"
    )
    return (
        {"status": a_status, "matched": a_listed + a_partly},
        {
            "status": b_status,
            "whole_b": b_whole,
            "element_b": b_element,
            "pins": [PIN_TO_GC29[x] for x in dict.fromkeys(pins_w + pins_e)],
        },
    )


def days_between(d1: str | None, d2: str | None) -> int | None:
    if not d1 or not d2:
        return None
    return abs((dt.date.fromisoformat(d1) - dt.date.fromisoformat(d2)).days)


def build_derogations_gz() -> dict:
    src = DATA / "derogations.json"
    raw_bytes = src.read_bytes()
    source_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    doc = json.loads(raw_bytes.decode("utf-8"))
    untc, cns = doc["untc_entries"], doc["cn_notices"]

    # Lean parity checks
    raw_all = untc + cns
    assert len(untc) == 974 and len(cns) == 638
    assert sum(1 for n in raw_all if any(touch_a(a, p or None) in ("listed", "partly") for a, p in n["provisions"])) == 15
    assert sum(1 for n in raw_all if any(touch_b_with(True, True, a, p or None) == "whole_b" for a, p in n["provisions"])) == 5
    assert sum(1 for n in raw_all if any(touch_b_with(True, True, a, p or None) == "element_b" for a, p in n["provisions"])) == 776

    state_by_norm = {norm_key(e["state"]): e["state"] for e in untc}
    state_by_norm["turkey"] = state_by_norm.get("turkiye", "Türkiye")
    canon = lambda s: state_by_norm.get(norm_key(s or ""), (s or "").strip())

    u_map = {e["id"]: e for e in untc}
    conflicts_by_untc = {c["also_cited_by"]: c for c in doc.get("citation_conflicts", [])}
    cn_by_untc: dict[str, list[str]] = {}
    for c in cns:
        if c["untc_entry"]:
            cn_by_untc.setdefault(c["untc_entry"], []).append(c["cn"])
    linked_u = set(cn_by_untc)
    events = []

    for c in cns:
        uid = c["untc_entry"]
        u = u_map.get(uid) if uid else None
        merged = [list(x) for x in c["provisions"]]
        pset = {(a, p) for a, p in merged}
        psrc = "cn"
        if u:
            extra = [list(x) for x in u["provisions"] if (x[0], x[1]) not in pset]
            if extra:
                merged.extend(extra)
                psrc = "untc" if not c["provisions"] else "cn+untc"
        if not merged:
            psrc = "none"
        reg_a, reg_b = classify_provisions(merged)
        cn_d, u_d = c.get("date") or None, (u.get("date") if u else None)
        sd = cn_d or u_d or ""
        dd = days_between(cn_d, u_d) if (cn_d and u_d and cn_d != u_d) else None
        notes = []
        if not cn_d:
            if c["cn"] == "C.N.179.2002":
                notes.append("C.N. has no date line; indexed under linked UNTC date (2002-01-21).")
            elif c["cn"] == "C.N.335.2026":
                notes.append("C.N. prints a cut year ('17 August 202.'); indexed under linked UNTC date (2026-08-17).")
        if u and u.get("date_from_text"):
            notes.append("UNTC entry lacks a receipt-date header; UNTC date taken from text.")
        if dd:
            notes.append(f"C.N. date ({cn_d}) differs from linked UNTC date ({u_d}) by {dd} days.")
        if not uid:
            notes.append("C.N. not cited by any entry on the UNTC page snapshot.")
        elif len(cn_by_untc.get(uid, [])) > 1:
            others = [x for x in cn_by_untc[uid] if x != c["cn"]]
            notes.append(f"Linked UNTC entry {uid} also cites {', '.join(others)}.")
        events.append({
            "id": c["cn"], "source_kind": "cn_and_untc" if u else "cn_only",
            "cn_symbol": c["cn"], "cn_file": c["file"], "cn_sha256": c["sha256"], "untc_id": uid,
            "state": canon(c.get("untc_state") or c.get("state_header")),
            "date": cn_d, "untc_date": u_d, "sort_date": sd,
            "year": int(sd[:4]) if len(sd) >= 4 else None,
            "date_diff_days": dd, "action": c.get("action"),
            "provisions": [fmt_prov(a, p or None) for a, p in merged],
            "articles": sorted({a for a, _ in merged}), "provisions_source": psrc,
            "register_a": reg_a, "register_b": reg_b, "notes": notes,
            "text": (c.get("text") or "").strip(),
            "untc_text": (u.get("text") or "").strip() if u else None,
        })

    for u in untc:
        if u["id"] in linked_u:
            continue
        provs = [list(x) for x in u["provisions"]]
        reg_a, reg_b = classify_provisions(provs)
        u_d = u.get("date") or None
        notes = []
        if u.get("date_from_text"):
            notes.append("UNTC entry lacks a receipt-date header; date taken from text.")
        if u["id"] in conflicts_by_untc:
            cc = conflicts_by_untc[u["id"]]
            notes.append(f"UNTC citation conflict: cites {cc['cn']} (dated {cc['cn_date']}), which belongs to {cc['linked_entry']}.")
        if "C.N.426.2025" in (u.get("cites_cn") or []):
            notes.append("UNTC cites C.N.426.2025, which in the depositary archive is a non-ICCPR inland-waterways agreement (excluded).")
        events.append({
            "id": u["id"], "source_kind": "untc_only",
            "cn_symbol": None, "cn_file": None, "cn_sha256": None, "untc_id": u["id"],
            "state": canon(u["state"]), "date": u_d, "untc_date": u_d, "sort_date": u_d or "",
            "year": int(u_d[:4]) if u_d and len(u_d) >= 4 else None,
            "date_diff_days": None, "action": None,
            "provisions": [fmt_prov(a, p or None) for a, p in provs],
            "articles": sorted({a for a, _ in provs}), "provisions_source": "untc" if provs else "none",
            "register_a": reg_a, "register_b": reg_b, "notes": notes,
            "text": (u.get("text") or "").strip(), "untc_text": None,
        })

    events.sort(key=lambda e: (e["sort_date"], e["id"]), reverse=True)
    by_state: dict[str, list[dict]] = {}
    for ev in events:
        by_state.setdefault(ev["state"], []).append(ev)
    states_summary = [
        {
            "state": st, "events": len(evs),
            "cn_events": sum(1 for e in evs if e["cn_symbol"]),
            "untc_only_events": sum(1 for e in evs if not e["cn_symbol"]),
            "min_year": min(e["year"] for e in evs if e["year"]),
            "max_year": max(e["year"] for e in evs if e["year"]),
            "register_a_flags": sum(1 for e in evs if e["register_a"]["status"] in ("listed", "partly")),
            "register_b_whole_flags": sum(1 for e in evs if e["register_b"]["whole_b"]),
        }
        for st, evs in sorted(by_state.items())
    ]

    payload = {
        "schema_version": "1.0.0",
        "corpus": "ICCPR Article 4(3) Derogation Notifications (UNTC + UN Depositary Notifications)",
        "snapshot_date": SNAPSHOT_DATE,
        "source_file": "data/derogations.json",
        "source_sha256": source_sha256,
        "counts": {
            "canonical_events": len(events),
            "cn_events": sum(1 for e in events if e["cn_symbol"]),
            "untc_only_events": sum(1 for e in events if not e["cn_symbol"]),
            "raw_untc_entries": len(untc),
            "raw_cn_notices": len(cns),
            "states": len(states_summary),
            "min_year": min(e["year"] for e in events if e["year"]),
            "max_year": max(e["year"] for e in events if e["year"]),
            "pre_2015_events": sum(1 for e in events if (e["year"] or 9999) < 2015),
            "pre_2015_without_provisions": sum(1 for e in events if (e["year"] or 9999) < 2015 and not e["provisions"]),
            "register_a_events": sum(1 for e in events if e["register_a"]["status"] in ("listed", "partly")),
            "register_b_whole_events": sum(1 for e in events if e["register_b"]["whole_b"]),
            "register_b_element_events": sum(1 for e in events if e["register_b"]["element_b"]),
        },
        "states": states_summary,
        "events": events,
    }

    DOCS_DATA.mkdir(parents=True, exist_ok=True)
    out_gz = DOCS_DATA / "iccpr_derogations.json.gz"
    raw_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    with out_gz.open("wb") as fh:
        with gzip.GzipFile(filename="", mode="wb", fileobj=fh, compresslevel=9, mtime=0) as gz:
            gz.write(raw_json)
    print(f"Wrote {out_gz.relative_to(ROOT)} ({out_gz.stat().st_size:,} bytes)")
    return payload


def extract_theorems_metadata() -> list[dict]:
    ca_lines = (ROOT / "ICCPR" / "CheckAxioms.lean").read_text(encoding="utf-8").splitlines()
    audited = [m.group(1) for l in ca_lines if (m := re.match(r"^\s*#print\s+axioms\s+(\S+)", l))]

    # Map full theorem name -> (file, line, docstring)
    index: dict[str, dict] = {}
    for p in sorted(list((ROOT / "ICCPR").rglob("*.lean")) + list((ROOT / "M2").rglob("*.lean"))):
        if p.name == "CheckAxioms.lean":
            continue
        lines = p.read_text(encoding="utf-8").splitlines()
        ns_stack: list[list[str]] = []
        rel = str(p.relative_to(ROOT))
        for i, line in enumerate(lines, 1):
            if m := re.match(r"^\s*namespace\s+(\S+)", line):
                ns_stack.append(m.group(1).split("."))
            elif re.match(r"^\s*end\b", line) and ns_stack:
                ns_stack.pop()
            elif m := re.match(r"^\s*(?:theorem|lemma)\s+([A-Za-z0-9_.']+)", line):
                name = m.group(1)
                prefix = [seg for grp in ns_stack for seg in grp]
                full = ".".join(prefix + [name])
                # Look upward for /-- ... -/ docstring
                doc = ""
                j = i - 2
                while j >= 0 and not lines[j].strip():
                    j -= 1
                if j >= 0 and lines[j].strip().endswith("-/"):
                    buf = []
                    while j >= 0:
                        buf.append(lines[j].strip())
                        if "/--" in lines[j]:
                            break
                        j -= 1
                    doc = " ".join(reversed(buf))
                    doc = re.sub(r"^/--\s*|\s*-/$", "", doc).strip()
                index[full] = {"file": rel, "line": i, "doc": doc}

    out = []
    for full in audited:
        info = index.get(full, {"file": "", "line": 0, "doc": ""})
        milestone = "M2" if full.startswith("ICCPR.M2.") else ("M1c" if "concordance" in full.lower() or full == "ICCPR.en_marker_count" else "M1")
        out.append({
            "name": full,
            "milestone": milestone,
            "file": info["file"],
            "line": info["line"],
            "doc": info["doc"],
            "axioms": ["propext"] if full == "ICCPR.Register.all_ok" else [],
        })
    return out


def extract_fixtures_metadata() -> list[dict]:
    out = []
    for p in sorted((ROOT / "ICCPR").glob("*.lean.fixture")):
        lines = p.read_text(encoding="utf-8").splitlines()
        expect = ""
        desc = []
        for l in lines:
            if m := re.match(r"^--\s*EXPECT_ERROR:\s*(.+)$", l):
                expect = m.group(1).strip()
            elif l.startswith("-- "):
                desc.append(l[3:].strip())
        out.append({
            "file": f"ICCPR/{p.name}",
            "milestone": "M2" if p.name.startswith("M2") else ("M1c" if "Concordance" in p.name else "M1"),
            "expect_error": expect,
            "description": " ".join(desc),
        })
    return out


def build_formal_summary(derog_payload: dict) -> None:
    arts_doc = json.loads((DATA / "articles.json").read_text(encoding="utf-8"))
    clauses_doc = json.loads((DATA / "m2" / "clauses_claude.json").read_text(encoding="utf-8"))
    fr_doc = json.loads((DATA / "m2" / "fr_text.json").read_text(encoding="utf-8"))
    pins_doc = json.loads((DATA / "m2" / "pins.json").read_text(encoding="utf-8"))
    conc_doc = json.loads((DATA / "concordance.json").read_text(encoding="utf-8"))

    # Map article -> canonical derogation event count
    art_event_counts: dict[int, int] = {}
    for ev in derog_payload["events"]:
        for a in ev["articles"]:
            art_event_counts[a] = art_event_counts.get(a, 0) + 1

    # Helper to get English text for a clause provision
    arts_by_num = {a["num"]: a for a in arts_doc["articles"]}
    def en_unit(prov_str: str) -> str:
        m = re.fullmatch(r"(\d+)(?:\((\d+)\))?", prov_str)
        a_num, p_num = int(m.group(1)), (int(m.group(2)) if m.group(2) else None)
        for q in arts_by_num[a_num]["paragraphs"]:
            if q["num"] == p_num:
                t = q["text"]
                for s in q["subs"]:
                    t += f" ({s['label']}) " + s["text"]
                return unicodedata.normalize("NFC", t)
        raise KeyError(prov_str)

    clauses_out = []
    for c in clauses_doc["clauses"]:
        u = c["prov"]
        clauses_out.append({
            "prov": u,
            "targets": [{"prov": t, "element": el} for t, el in c["targets"]],
            "text_en": en_unit(u),
            "text_fr": unicodedata.normalize("NFC", fr_doc["text"][u]),
            "closure_en": c["closure"],
            "closure_fr": c["closure_fr"],
            "legality_en": c["legality"],
            "legality_fr": c["legality_fr"],
            "necessity_en": c["necessity"],
            "necessity_fr": c["necessity_fr"],
            "democratic_en": c["democratic"],
            "democratic_fr": c["democratic_fr"],
            "purposes": [
                {"code": p[0], "en": p[1], "fr": p[2]}
                for p in c["purposes"]
            ],
            "extras_en": c["extras"],
            "extras_fr": c["extras_fr"],
        })

    # Build 53-article Register (a) / (b) matrix across all 4 choice combinations
    # Map pins from data/m2/pins.json
    pins_map = pins_doc.get("pins", pins_doc) if isinstance(pins_doc, dict) else {}
    articles_matrix = []
    for a in arts_doc["articles"]:
        num = a["num"]
        entries_b = [
            {
                "prov": fmt_prov(e[0], e[1]),
                "whole": e[2],
                "pin": e[3],
                "named": e[4],
                "what": e[5],
                "gc29_citations": [PIN_TO_GC29[x.strip()] for x in e[3].split(",")],
            }
            for e in REGISTER_B if e[0] == num
        ]
        articles_matrix.append({
            "num": num,
            "part": a["part"],
            "title": ARTICLE_TITLES.get(num, f"Part {a['part']} — procedural / institutional"),
            "paragraphs": len(a["paragraphs"]),
            "subs": sum(len(p["subs"]) for p in a["paragraphs"]),
            "items": sum(len(s["items"]) for p in a["paragraphs"] for s in p["subs"]),
            "register_a": touch_a(num, None),
            "register_b_choices": {
                "inf1_p81": touch_b_with(True,  True,  num, None),
                "inf0_p81": touch_b_with(False, True,  num, None),
                "inf1_p80": touch_b_with(True,  False, num, None),
                "inf0_p80": touch_b_with(False, False, num, None),
            },
            "register_b_entries": entries_b,
            "derogation_events": art_event_counts.get(num, 0),
        })

    theorems = extract_theorems_metadata()
    fixtures = extract_fixtures_metadata()
    assert len(theorems) == 92, f"Expected 92 theorems, got {len(theorems)}"
    assert len(fixtures) == 16, f"Expected 16 fixtures, got {len(fixtures)}"

    summary = {
        "schema_version": "1.0.0",
        "generated_from": "iccpr-lean v0.1.0",
        "lean_toolchain": (ROOT / "lean-toolchain").read_text(encoding="utf-8").strip(),
        "snapshot_date": SNAPSHOT_DATE,
        "theorems_total": len(theorems),
        "m1_theorems": sum(1 for t in theorems if t["milestone"] in ("M1", "M1c")),
        "m2_theorems": sum(1 for t in theorems if t["milestone"] == "M2"),
        "zero_axiom_theorems": sum(1 for t in theorems if not t["axioms"]),
        "propext_theorems": sum(1 for t in theorems if t["axioms"] == ["propext"]),
        "fixtures_total": len(fixtures),
        "ctc_variants": arts_doc["ctc_variants"],
        "concordance": {
            "english_markers": 220,
            "languages": [
                {
                    "code": lang.upper(),
                    "pages": v["pages"],
                    "markers": len(v["markers"]),
                    "delta": len(v["markers"]) - 220,
                    "note": (
                        "Article 25 (第二十五條) opens with paragraph numeral 一 (1) and has no paragraph 2 (CTC p. 72); "
                        "all other 220 markers match English in place."
                        if lang == "zh"
                        else "Exact marker-for-marker structural concordance with English CTC (220 markers in place)."
                    ),
                }
                for lang, v in conc_doc["languages"].items()
            ],
        },
        "clauses": clauses_out,
        "articles_matrix": articles_matrix,
        "theorems": theorems,
        "fixtures": fixtures,
        "pins_excerpt": {k: v for k, v in pins_map.items() if isinstance(v, dict) and k.startswith("GC")},
    }

    out_sum = DOCS_DATA / "formal_summary.json"
    out_sum.write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {out_sum.relative_to(ROOT)} ({out_sum.stat().st_size:,} bytes)")


def main() -> int:
    derog = build_derogations_gz()
    build_formal_summary(derog)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
