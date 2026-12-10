#!/usr/bin/env python3
"""Build the blind cross-check packet for milestone M1 (../packet_m1/), following ../crosscheck/.

The packet holds only primary sources, the task list and the rules. It holds nothing from the Lean model or
from the extraction: no counts, no flags, no provisions. How the C.N. sample was drawn (which strata) is written
outside the packet, to ../claude_export_m1/sampling.json.

Tasks (schema: ../crosscheck/schemas.json):
  - article_structure: all 53 articles (English text);
  - internal_ref: one task per article (53), so that the task list does not reveal how many paragraphs an article has;
  - derogation_cn: 80 depositary notifications. Every C.N. that names a provision listed in article 4 (2), every C.N.
    whose date is not stated or differs from the UNTC page, every C.N. with a citation anomaly, and a seeded random
    sample of the rest.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import pathlib
import random
import shutil
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent          # iccpr_lean/
PROJECT = ROOT.parent                                           # vclt_iccpr_2026-12/
PACKET = PROJECT / "packet_m1"
EXPORT = PROJECT / "claude_export_m1"
KIT = PROJECT / "crosscheck"
DATA = ROOT / "data"
COVENANT_JSON = pathlib.Path("/Users/lszoszk/Desktop/AI/travaux/data/concordance/covenants_final_checked.json")
COVENANT_PDF = pathlib.Path("/Users/lszoszk/Desktop/AI/travaux/data/raw/A_RES_2200_XXI-EN.pdf")
SAMPLE_SIZE = 80
SEED = 20261210

ND = {6, 7, 11, 15, 16, 18}


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def listed(a: int, p: int) -> bool:
    return a in ND or (a == 8 and p in (0, 1, 2))


def covenant_text() -> tuple[str, dict[int, tuple[int, int]]]:
    """Render the checked English text: a header, then 'Article N' and the article's text as stored."""
    src = json.loads(COVENANT_JSON.read_text())
    arts = src["instruments"]["ICCPR"]
    assert sorted(int(k) for k in arts) == list(range(1, 54))
    lines = [
        "International Covenant on Civil and Political Rights (English)",
        f"Source: {src['source']}.",
        "Rendering: each article's stored text, preceded by a line 'Article N'. Headings of Parts are not included.",
        "",
    ]
    spans = {}
    for n in range(1, 54):
        start = len(lines) + 1
        lines.append(f"Article {n}")
        lines.extend(arts[str(n)].split("\n"))
        spans[n] = (start, len(lines))
        lines.append("")
    return "\n".join(lines) + "\n", spans


def sample_cn(d: dict) -> tuple[list[dict], dict]:
    cns = d["cn_notices"]
    by_id = {c["cn"]: c for c in cns}
    untc_date = {e["id"]: e["date"] for e in d["untc_entries"]}
    strata: dict[str, list[str]] = {"names_listed_provision": [], "date_not_stated": [], "date_differs_from_untc": [],
                                    "citation_anomaly": []}
    for c in cns:
        if any(listed(a, p) for a, p in c["provisions"]):
            strata["names_listed_provision"].append(c["cn"])
        if not c["date"]:
            strata["date_not_stated"].append(c["cn"])
        elif c.get("untc_entry") and untc_date.get(c["untc_entry"]) and untc_date[c["untc_entry"]] != c["date"]:
            strata["date_differs_from_untc"].append(c["cn"])
        if not c.get("untc_entry"):
            strata["citation_anomaly"].append(c["cn"])
    for conflict in d["citation_conflicts"]:
        strata["citation_anomaly"].append(conflict["cn"])
    forced = sorted({x for v in strata.values() for x in v})
    rest = sorted(set(by_id) - set(forced))
    rng = random.Random(SEED)
    strata["random_rest"] = sorted(rng.sample(rest, SAMPLE_SIZE - len(forced)))
    chosen = forced + strata["random_rest"]
    rng.shuffle(chosen)
    return [by_id[x] for x in chosen], {k: sorted(set(v)) for k, v in strata.items()}


RULES = """# Schema and rules: cross-check packet M1 (ICCPR, variant B)

Milestone M1 covers three things:
- the structure of the 53 articles of the International Covenant on Civil and Political Rights (English text);
- the numbered cross-references inside the Covenant;
- a sample of 80 depositary notifications (C.N.) under article 4 (3).

The task types and field names follow the shared schema (`tools/schemas.json`). This file defines what each field means for this packet. Where this file is stricter than the schema, this file applies.

## 1. Quarantine

- Read only files inside this folder.
- Write only inside `out/`:
  - `out/blind_extract.jsonl`, one record per task;
  - `out/NOTES.md`, optional, for hard cases only, with no counts or totals.
- Before finishing, run `python3 tools/check_neon.py --mode phase1 --packet .` until it reports 0 errors. Add `--normalize-ws` only if a quote differs from the source only in whitespace.

## 2. Record format (one JSON object per line)

```json
{"item_id": "M1-ART-04", "task_type": "article_structure", "dedup_key": "art:4:en",
 "data": {...}, "evidence": [{"source_pin": "iccpr_en.txt:L20-L25", "verbatim_quote": "..."}],
 "confidence": "high", "note": ""}
```

- **`evidence`:** one or more objects, each with a `source_pin` and a `verbatim_quote`.
  - `source_pin` is a path relative to `PRIMARY_SOURCES/`, with a line range: `file.txt:L12-L18` or `file.txt:L12`.
  - `verbatim_quote` must be copied character for character from those lines.
  - Quote the passages that support each value you record.
- **`confidence`:** one of `high`, `medium`, `low`.
- **`note`:** a string; use `""` if you have nothing to add.
- **`dedup_key`:**
  - `art:<N>:en` for article_structure;
  - `ref:<N>` for internal_ref;
  - `cn:<C.N. symbol>` for derogation_cn.

**PartialDate.** Record only what the source states; never add a day or month that is not written.

| Kind | JSON form | Use |
|---|---|---|
| Full date | `{"kind": "ymd", "year": 2020, "month": 6, "day": 9}` | day, month and year all stated |
| Month | `{"kind": "ym", "year": 2020, "month": 6}` | |
| Year | `{"kind": "y", "year": 2020}` | |
| Range | `{"kind": "span", "lo": 20200601, "hi": 20200630}` | |
| Not stated | `{"kind": "not_stated"}` | |
| Ongoing | `{"kind": "ongoing"}` | the text says "until further notice", "indefinitely", or similar |

**Provision strings.** Use these forms: `"12"`, `"12(1)"`, `"41(1)(b)"`, `"8(3)(c)(i)"`.
- Article number first, then the paragraph number in brackets, then the letter, then the roman-numeral item.
- Write only the precision the text states. "Article 12" is `"12"`. "Article 12, paragraph 1", "12 (1)", "12.1" and "12/1" are all `"12(1)"`.

## 3. article_structure (53 tasks, `PRIMARY_SOURCES/iccpr_en.txt`)

| Field | Meaning |
|---|---|
| `article` | the article number (integer) |
| `language` | `"en"` |
| `paragraph_count` | the number of numbered paragraphs ("1.", "2.", ...); `0` if the article is not divided into numbered paragraphs |
| `subparagraph_counts` | an object with one key per numbered paragraph (`"1"`, `"2"`, ...), or the single key `"unnumbered"` for an article without numbered paragraphs. Each value is the number of lettered sub-paragraphs ("(a)", "(b)", ...) in that paragraph, `0` if none. Roman-numeral items ("(i)", "(ii)") are not counted. |
| `has_unnumbered_intro` | `true` if the article contains text outside any numbered paragraph, else `false` |
| `corrigenda_applied` | the corrigenda the source file says were applied; `[]` if it names none |
| `source_page_range` | the line range of the article in `iccpr_en.txt`, from its "Article N" line to its last line, written `"L<start>-L<end>"` |

`iccpr_en.txt` is a plain-text rendering of the UN printed text, checked against the page images. `A_RES_2200_XXI-EN.pdf` is the printed resolution, which also holds the ICESCR and the Optional Protocol; use it to check the rendering if needed. Quotes must come from the `.txt` file.

## 4. internal_ref (53 tasks, one per article, `PRIMARY_SOURCES/iccpr_en.txt`)

| Field | Meaning |
|---|---|
| `source_article` | the article number (integer) |
| `source_paragraph` | always `null`: the task covers the whole article |
| `target_refs` | every numbered reference in the article to a provision of the Covenant, written `"<where>><target>"` (see below); `[]` if none |
| `ref_kind` | the kind of the article's references (below); `"other"` if the article has none |

**What counts as a reference.** Count only references that state a number or a letter:
- "article 28";
- "article 30, paragraph 4";
- "paragraph 2 of this article";
- "paragraph 1 of the same article";
- "sub-paragraph (b)";
- "Paragraph 3 (a)";
- "articles 6, 7, 8 (paragraphs 1 and 2) ..." (one entry per provision).

Do not count:
- "this article" or "the present article";
- "the present Covenant" or "the present Part";
- "the preceding articles";
- "the above-mentioned rights";
- "the rights recognized herein";
- references to other instruments (the Charter, the Optional Protocol, other treaties).

**`<where>`** is the smallest numbered unit of the article that contains the reference:
- a paragraph: `"19(3)"`;
- a lettered sub-paragraph: `"8(3)(b)"`;
- a roman-numeral item: `"41(1)(h)(i)"`;
- for text outside numbered paragraphs, the article alone (`"25"`) or its letter (`"52(a)"`).

**`<target>`** is the referenced provision at the precision written. "paragraph 2 of this article" in 19 (3) is `"19(3)>19(2)"`; "sub-paragraph (b)" in 8 (3) (c) (i) is `"8(3)(c)(i)>8(3)(b)"`.

**`ref_kind`:**
- `non_derogable_list`: the reference lists provisions from which no derogation may be made;
- `limitation_crossref`: the provision allows restrictions on the rights in the referenced provision;
- `procedural_crossref`: the reference links steps of the Covenant's institutional, reporting, communication, conciliation, signature, ratification, entry-into-force or amendment procedures;
- `scope_or_saving_clause`: the reference sets the scope of, or an exception to, the referenced provision (including "the distinctions mentioned in article 2");
- `other`: anything else, and articles with no reference.

## 5. derogation_cn (80 tasks, `PRIMARY_SOURCES/cn/<symbol>.txt`)

Each `.txt` is the `pdftotext -layout` output of the PDF in `PRIMARY_SOURCES/cn_pdf/`. Quote from the `.txt`.

| Field | Meaning |
|---|---|
| `cn_symbol` | the symbol in the reference line, in the form `"C.N.<number>.<year>"` |
| `state_party` | the State name in the heading line ending ": NOTIFICATION UNDER ARTICLE 4 (3)" (or ": COMMUNICATION RELATING TO NOTIFICATIONS UNDER ARTICLE 4 (3)"), copied exactly as printed, capitals included; `""` if the notice has no such line |
| `notification_kind` | `initial`, `extension`, `modification`, `termination`, `correction` or `other_or_unclear` (below) |
| `notification_date` | the first date in the text that follows the words "effected on" or "originally received on"; `not_stated` if there is none. If that date is not printed in full (for example a truncated year), record only what is printed; a day and month without a year is `not_stated`. Never take the missing part from another date in the notice. |
| `effective_start` | the date from which the measures, the derogation or the extension take effect, as stated ("as from", "with effect from", "starting on"). The date of a decree or declaration counts only if the text says the measures apply from that date; otherwise `not_stated`. |
| `effective_end` | the date on which they end, as stated; `ongoing` if the text says they last until further notice or indefinitely. If the text gives only a duration ("for 30 days"), use `not_stated` and put the duration in `note`; never compute an end date. |
| `articles_derogated` | the ICCPR provisions the notice says the State derogates or may derogate from, or suspends or restricts under the derogation, as provision strings. Also list provisions whose derogation is extended, and, in a termination, the provisions whose derogation ends. Do not list provisions named only to say they are not derogated from, quoted as context, or provisions of other instruments (constitutions, decrees, laws, the European or American Convention, the ICESCR). Never list article 4 itself. List only provisions the text identifies by number: if the notice names a right without its article number ("freedom of movement"), do not map it to an article; mention it in `note`. |
| `touches_art4_2_list` | from `articles_derogated` and the text of article 4 (2): `"yes"` if it contains a provision listed there (articles 6, 7, 11, 15, 16 or 18, or 8 (1) or 8 (2), at any precision); `"indeterminate"` if the only possible match is article 8 without a paragraph; `"no"` otherwise. This is a structural flag, not a finding of a violation. |
| `date_ambiguity_flag` | `true` if any of these holds, else `false`: (a) `notification_date` is not a full date; (b) the notice gives two different dates for the depositary action ("originally received on" and "effected on"); (c) `effective_start` or `effective_end` is recorded as `ym`, `y` or `span`, or the text gives two different dates for it. A duration without an end date does not by itself set the flag. |

**Choosing `notification_kind`.** If several kinds apply, take the first that applies in this order: `correction`, `termination`, `modification`, `extension`, `initial`.
- `modification` means the set of derogated provisions, the territory or the measures changes.
- `extension` means the same derogation is prolonged.
- `initial` means a new state of emergency or derogation is notified.
- Use `other_or_unclear` when none fits.
"""


def main() -> None:
    d = json.loads((DATA / "derogations.json").read_text())
    if PACKET.exists():
        shutil.rmtree(PACKET)
    src = PACKET / "PRIMARY_SOURCES"
    (src / "cn").mkdir(parents=True)
    (src / "cn_pdf").mkdir()
    (PACKET / "out").mkdir()
    (PACKET / "tools").mkdir()
    EXPORT.mkdir(exist_ok=True)

    text, spans = covenant_text()
    (src / "iccpr_en.txt").write_text(text, encoding="utf-8")
    shutil.copy2(COVENANT_PDF, src / COVENANT_PDF.name)

    chosen, strata = sample_cn(d)
    cn_dir = pathlib.Path(d["cn_dir"])
    tasks = []
    for n in range(1, 54):
        tasks.append({"item_id": f"M1-ART-{n:02d}", "task_type": "article_structure", "source_files": ["iccpr_en.txt"],
                      "metadata": {"article": n, "language": "en"}})
    for n in range(1, 54):
        tasks.append({"item_id": f"M1-REF-{n:02d}", "task_type": "internal_ref", "source_files": ["iccpr_en.txt"],
                      "metadata": {"article": n}})
    for k, c in enumerate(chosen, 1):
        pdf = cn_dir / c["file"]
        txt = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
        name = c["cn"] + ".txt"
        (src / "cn" / name).write_text(txt, encoding="utf-8")
        shutil.copy2(pdf, src / "cn_pdf" / c["file"])
        tasks.append({"item_id": f"M1-CN-{k:03d}", "task_type": "derogation_cn",
                      "source_files": [f"cn/{name}", f"cn_pdf/{c['file']}"], "metadata": {}})
    (PACKET / "tasks.jsonl").write_text("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tasks), encoding="utf-8")
    (PACKET / "SCHEMA_AND_RULES.md").write_text(RULES, encoding="utf-8")
    for f in ("check_neon.py", "schemas.json"):
        shutil.copy2(KIT / f, PACKET / "tools" / f)

    files = {str(p.relative_to(PACKET)): sha(p) for p in sorted(PACKET.rglob("*")) if p.is_file()}
    manifest = {
        "milestone": "m1",
        "created_at": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(),
        "snapshot_ref": "sha256:" + sha(ROOT / "data_manifest.json"),
        "task_counts": {t: sum(1 for x in tasks if x["task_type"] == t)
                        for t in ("article_structure", "internal_ref", "derogation_cn")},
        "files_sha256": files,
    }
    (PACKET / "PACKET_MANIFEST.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n")

    # Outside the packet: how the sample was drawn, and where each article sits in iccpr_en.txt.
    (EXPORT / "sampling.json").write_text(json.dumps({
        "seed": SEED, "sample_size": SAMPLE_SIZE, "strata": strata,
        "item_to_cn": {t["item_id"]: c["cn"] for t, c in zip(tasks[106:], chosen)},
        "note": "Forced strata come from the M1 extraction; per-item agreement on this sample is not a population "
                "estimate.",
        "article_line_spans": {str(n): f"L{a}-L{b}" for n, (a, b) in spans.items()},
    }, indent=1, ensure_ascii=False) + "\n")
    print(f"packet_m1: {len(tasks)} tasks ({manifest['task_counts']}), {len(files)} files; "
          f"forced C.N. {SAMPLE_SIZE - len(strata['random_rest'])}, random {len(strata['random_rest'])}")


if __name__ == "__main__":
    main()
