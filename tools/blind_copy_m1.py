#!/usr/bin/env python3
"""Write ../claude_export_m1/claude_export_blind.jsonl: claude_export.jsonl without the marks that tell an
adjudicator which reader is Claude.

Removed: the provenance sentence at the start of each `note` (it is in claude_export_m1/README.md), and the date
quotes export_claude_m1.py adds from the register (they start "effected on" / "originally received on"; the
notification date is not in dispute). Fields are unchanged, so diff_claude_vs_neon.py gives the same numbers.
"""

import json
import pathlib
import re

EXPORT = pathlib.Path(__file__).resolve().parent.parent.parent / "claude_export_m1"
PROVENANCE = re.compile(
    r"^(cn_symbol, state_party, notification_date: Lean M1 register\. Other fields: blind Claude reading "
    r"\(not encoded in M1\)\.|Lean M1 text tree \(ICCPR/Text\.lean\); source_page_range is the line span in "
    r"iccpr_en\.txt\.|target_refs: Lean M1 references \(ICCPR/References\.lean\)\. ref_kind: Claude's "
    r"classification by article, not encoded in Lean\.)\s*")

out = []
for line in (EXPORT / "claude_export.jsonl").read_text().splitlines():
    r = json.loads(line)
    r["note"] = PROVENANCE.sub("", r.get("note", ""))
    r["evidence"] = [e for e in r["evidence"] if not re.match(r"(effected|originally\s+received)\s+on\b",
                                                              e["verbatim_quote"])] or r["evidence"]
    out.append(json.dumps(r, ensure_ascii=False))
(EXPORT / "claude_export_blind.jsonl").write_text("\n".join(out) + "\n")
print(f"claude_export_blind.jsonl: {len(out)} records")
