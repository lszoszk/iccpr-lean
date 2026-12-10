#!/usr/bin/env python3
"""Fix line pins of verbatim quotes in a JSONL reading: if a quote is not in its pinned lines but occurs in the
pinned file, re-pin it to the occurrence nearest the stated line. The quote text is never changed. Changes are
logged to <file>.repin_log.json. Quotes found nowhere in the file are reported and left as they are."""
import json
import pathlib
import sys

PACKET = pathlib.Path(__file__).resolve().parent.parent.parent / "packet_m1" / "PRIMARY_SOURCES"


def repin(path: pathlib.Path) -> None:
    rows = [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
    log, missing = [], []
    for r in rows:
        for ev in r.get("evidence", []):
            pin, q = ev["source_pin"], ev["verbatim_quote"]
            rel, _, rng = pin.partition(":L")
            lines = (PACKET / rel).read_text(encoding="utf-8").splitlines()
            a, _, b = rng.partition("-L")
            a = int(a); b = int(b) if b else a
            if q in "\n".join(lines[a - 1:b]):
                continue
            span = b - a
            hits = [s for s in range(1, len(lines) + 1)
                    for e in [min(len(lines), s + max(span, q.count("\n")))]
                    if q in "\n".join(lines[s - 1:e])]
            if not hits:
                missing.append({"item_id": r["item_id"], "pin": pin, "quote": q})
                continue
            s = min(hits, key=lambda h: abs(h - a))
            e = min(len(lines), s + max(span, q.count("\n")))
            new = f"{rel}:L{s}" if e == s else f"{rel}:L{s}-L{e}"
            log.append({"item_id": r["item_id"], "old": pin, "new": new})
            ev["source_pin"] = new
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    pathlib.Path(str(path) + ".repin_log.json").write_text(json.dumps({"repinned": log, "not_found": missing},
                                                                      indent=1, ensure_ascii=False) + "\n")
    print(f"{path.name}: repinned {len(log)}, not found {len(missing)}")
    for m in missing:
        print("   NOT FOUND", m)


for p in sys.argv[1:]:
    repin(pathlib.Path(p))
