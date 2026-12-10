#!/usr/bin/env python3
"""Derogation register (ICCPR art. 4(3)) from two depositary sources.

1. UNTC, Chapter IV.4, section "Notifications under Article 4 (3) of the Covenant (Derogations)", saved
   6 October 2026: every notification since 1976, by State, under its date of receipt; texts sometimes abridged.
2. The depositary notifications (C.N.) under art. 4(3) as PDFs, 2015-2026 (and one from 2002): full texts,
   date on which the action was effected.

Output: data/derogations.json with
  - untc_entries: state, date of receipt, text;
  - cn_notices: C.N. symbol, state(s), date effected, text, link to the UNTC entry of the same State and date;
  - for every entry, the Covenant provisions it mentions (article, paragraph), with the sentence they come from.
A mention is a mention, not a finding that the State derogated from that provision: a notification may name an
article to say it is NOT derogated from, or to quote it. Mentions of article 4 itself (the procedure) are kept
apart. Articles of constitutions, decrees, laws or other treaties are excluded by the context rule below; the
second reading checks a sample.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import os
import pathlib
import bisect
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
# Set ICCPR_UNTC_SOURCES to use another copy (Neon M1C-P3-08); data_manifest.json holds the hashes.
VCLT = pathlib.Path(os.environ.get("ICCPR_UNTC_SOURCES", "/Users/lszoszk/Desktop/vclt-interpreter/sources"))
UNTC_HTML = VCLT / "untc" / "UNTC_IV-4_2026-10-06.html"
CN_DIR = VCLT / "untc" / "cn"

MONTHS = {m: i for i, m in enumerate(
    "January February March April May June July August September October November December".split(), 1)}
DATE = re.compile(r"(\d{1,2})(?:st|nd|rd|th)? (January|February|March|April|May|June|July|August|September|October|November|December),? (\d{4})")


def iso(m: re.Match) -> str:
    return dt.date(int(m.group(3)), MONTHS[m.group(2)], int(m.group(1))).isoformat()


def plain(fragment: str) -> str:
    s = re.sub(r"<br\s*/?>|</p>", "\n", fragment)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s).replace("\xa0", " ")
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n", s)).strip()


# ---------------------------------------------------------------- UNTC
def untc_entries() -> list[dict]:
    t = UNTC_HTML.read_text(encoding="utf-8", errors="replace")
    i = t.index("dgNotifications")
    seg = t[i:t.index("</table>", i)]
    rows = re.findall(
        r'divParticipant" class="heading-two">(.*?)</div>\s*<div id="[^"]*divNotificationText" class="content-two">(.*?)</div>\s*</td>',
        seg, re.S)
    out = []
    for state_html, body in rows:
        state = plain(state_html)
        if not state:
            continue
        # An entry starts at a right-aligned paragraph that holds a date and nothing else.
        pieces = re.split(r"(<p align=right>.*?</p>)", body)
        cur = None
        for piece in pieces:
            m = re.fullmatch(r"<p align=right>\s*(.*?)\s*</p>", piece, re.S)
            dm = DATE.fullmatch(plain(m.group(1))) if m else None
            if dm:
                cur = {"state": state, "date": iso(dm), "text": ""}
                out.append(cur)
            elif cur is not None:
                cur["text"] += piece
        if cur is None and plain(body).strip():
            first = DATE.search(plain(body))
            if (state, iso(first)) not in DATE_FROM_TEXT_OK:
                raise SystemExit(f"UNTC entry with no date header: {state}, first date in text {iso(first)}. "
                                 "Read it, then add it to DATE_FROM_TEXT_OK.")
            out.append({"state": state, "date": iso(first), "text": body, "date_from_text": True})
        for e in out:
            if e["state"] == state:
                e["text"] = plain(e["text"])
    for k, e in enumerate(out):
        e["id"] = f"U{k + 1:04d}"
    return out


# ---------------------------------------------------------------- C.N.
CN_HEAD = re.compile(r"^\s*([^\W\d_a-z][^:\n]{1,60}?)\s*:\s*(NOTIFICATION UNDER ARTICLE 4 ?\(3\)|COMMUNICATION RELATING TO NOTIFICATIONS UNDER ARTICLE 4 ?\(3\))", re.M)
# State names in C.N. headers that differ from the UNTC list
STATE_ALIASES = {"TURKEY": "Türkiye", "TÜRKIYE": "Türkiye"}
# UNTC entries that have no date-of-receipt header, so their date is the first date in the text. Each was read and
# its date checked; any other such entry stops the extraction until it is read (Neon, M1-RT-06).
# State of Palestine: "notification dated 30 March 2020", the date C.N.127.2020 gives as effected.
DATE_FROM_TEXT_OK = {("State of Palestine", "2020-03-30")}


def cn_notices() -> list[dict]:
    out = []
    for pdf in sorted(CN_DIR.glob("*.pdf"), key=lambda p: (int(p.stem.split(".")[2][:4]), int(p.stem.split(".")[1]))):
        text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout
        sym = re.search(r"C\.N\.\d+\.\d{4}", text)
        head = CN_HEAD.search(text)
        eff = re.search(r"(?:effected|originally received) on\s+" + DATE.pattern, re.sub(r"\s+", " ", text))
        state = head.group(1).strip() if head else None
        if len(text.strip()) > 50 and "COVENANT ON CIVIL AND POLITICAL RIGHTS" not in text[:600]:
            print(f"  excluded {pdf.name}: not a notification under the ICCPR ({text.split(chr(10))[0][:70]!r})")
            continue
        text_layer = len(text.strip()) > 50
        out.append({
            "cn": sym.group(0) if sym else pdf.stem.replace("CN.", "C.N.").replace("-Eng", ""),
            "file": pdf.name,
            "sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
            "state_header": state,
            "action": head.group(2) if head else None,
            "date": iso(eff) if eff else None,
            "text": re.sub(r"[ \t]+", " ", text),
            "text_layer": text_layer,
        })
    return out


# ---------------------------------------------------------------- mentions
# "article(s) 9 (3), 12 (1), 17, 19 (2) and 21", "Article 17, paragraph 1", "articles 8 (paragraphs 1 and 2)"
# "paragraph 2 and 21" is paragraph 2, then article 21: only the plural "paragraphs" takes a second number.
# Forms: 12 (1) and (2); 8 (paragraphs 1 and 2); 8§3, 14§3-c; 2/3; 17.1; 17, paragraph 1; 8, paragraphs 1 and 2.
# A number may carry a description in brackets: "12 (right to liberty of movement)", "17 (in respect of ...)".
# Numbers may be separated by semicolons: "articles 9 (1) and (2); 12 (1) and (2); 19 (2); and 21", but not
# when the next number opens a numbered point ("...; 2) The constitutional guarantees ...").
DESC = (r"(?:\s*\((?![^()]*(?:Constitution|Covenant|Pact|Decree|Law|Act|Code|Convention|Protocol))"
        r"[^()\d][^()]{0,100}\))?")
ITEM = (r"(\d{1,2})(?!\d)(?:\s*\((\d{1,2})\)(?:\s*and\s*\((\d{1,2})\))?"
        r"|\s*\(paragraphs?\s*(\d{1,2})(?: and (\d{1,2}))?\)"
        r"|\s*§\s*(\d{1,2})(?:-?[a-z]\b)?"
        r"|/(\d{1,2})(?!\d)|\.(\d{1,2})(?!\d)"
        r"|,? paragraph (\d{1,2})|,? paragraphs (\d{1,2}) and (\d{1,2}))?" + DESC)
LIST = re.compile(rf"\b[Aa]rt(?:icles?|s?\.)\s+\(?({ITEM}(?:\s*(?:,|and|or|,\s*and|,\s*or|&|;\s*and|;(?!\s*\d{{1,2}}\)))\s*{ITEM})*)\)?")
# Instruments a list of articles may belong to. "Pact" is the Covenant, except the Pact of San José; the
# International Covenant on Economic, Social and Cultural Rights is another instrument.
INSTRUMENT = re.compile(
    r"(?P<cov>International Covenant(?! on Economic)|the Covenant|said Covenant|above Covenant|ICCPR|"
    r"\b(?:the|said|this|above)\s+Pact\b(?!\s+of\s+San))|"
    r"(?P<other>Constitution(?!al)|constitution(?!al)|Decree|decree|\bLaw\b|\blaw No|\bAct\b|\bCode\b|\bCPC\b|Regulation|"
    r"Ordinance|Resolution|European Convention|Convention for the Protection|American Convention|Pact of San Jos|"
    r"International Covenant on Economic|ICESCR|"
    r"\bConvention\b|Charter|Protocol|Statute|Rules)")
PAGE_FURNITURE = re.compile(r"-\s?\d+\s?-\s*\(IV\.4\)|_{5,}")
# A full stop ends a sentence unless it ends an abbreviation ("Decree No. 455", "Art. 9", "U. N.").
_ABBR = r"(?<!\bNo)(?<!\bno)(?<!\bNos)(?<!\bArt)(?<!\bart)(?<!\bArts)(?<!\bpara)(?<!\bparas)(?<!\bp)(?<!\bpp)(?<!\b[A-Z])"
SENT_END = re.compile(_ABBR + r"\.\s")
# Where the look-ahead for another instrument stops: the end of the clause that holds the list.
CLAUSE_END = re.compile(_ABBR + r"\.\s|;|:|\bwhich\b|\bby\b|\bwhere\b|\bthat\b|\bwho\b")
# A numbered decree or law introduced by "under", "pursuant to" ... is the measure's legal basis, not the owner
# of the articles listed after it ("rights ... in the Covenant which are suspended under Executive Decree No. 455
# are as follows: article 12 ...").
ACTING_BEFORE = re.compile(r"(?:under|pursuant to|by|through|in accordance with)\s+(?:the\s+)?(?:[A-Z]\w+\s+){0,2}$")
ACTING_AFTER = re.compile(r"\s*(?:No\.?\s*)?\d")


def _owner_instruments(text: str, offset: int, flat: str) -> list:
    """Instruments named in `text` (which starts at `offset` in `flat`) that can own a list of articles."""
    out = []
    for x in INSTRUMENT.finditer(text):
        if x.group("other"):
            start, end = offset + x.start(), offset + x.end()
            if ACTING_BEFORE.search(flat[max(0, start - 40):start]) and ACTING_AFTER.match(flat[end:end + 12]):
                continue
        out.append(x)
    return out


def mentions(text: str) -> tuple[list[dict], list[dict]]:
    """Return (Covenant mentions, excluded mentions). Each mention: article, paragraph or None, rule, context.

    Rules, in order, for each list of articles:
    1. followed by "of/in/under the (International) Covenant", "the Pact" or "the ICCPR", with or without a comma
       before ("article 17, paragraph 1, of the Covenant"): Covenant; so is a list joined to such a list by a
       comma or "and" ("paragraph 3 of Article 2 and Articles 9 and 14 of the International Covenant");
    2. followed by "of"/"thereof"/"ibid" naming something else: excluded ("of that treaty", "of the aforementioned
       instrument" go on to rule 5);
    3. opens a bulleted quotation of the article ("• Article 17, paragraph 1: “No one shall ..."): Covenant;
    4. another instrument is named after it in the same clause ("articles 4, 8 ... , Articles 1, 2 of the
       Additional Protocol"): excluded;
    5. the nearest instrument named before it in the sentence is the Covenant: Covenant; another one: excluded.
       A numbered decree introduced by "under", "pursuant to" etc. does not count (it is the legal basis);
    6. no instrument named before it in the sentence:
       a. it continues, in the same sentence, a list already taken as the Covenant's ("... under: Article 12 (1),
          by a curfew ...; Article 14 (5), only where ...; Article 19, by ..., and Article 21, by ...");
       b. it follows "derogation from (the provisions of) article(s)";
       c. it follows "corresponding to article(s)" (UNTC summaries: "rights ... corresponding to articles");
       d. it quotes an article ("Article 17.- “1. No one ...") right after a quoted article taken as the
          Covenant's, with no other list and no instrument outside the quotation marks in between;
       e. its sentence goes on to say "derogated" and names no instrument ("the rights protected by Articles 9
          and 14 as previously advised, continue to be derogated");
       otherwise excluded.
    "paragraph 3 of Article 2" and "para 3 of Article 2" give article 2, paragraph 3.
    Rules 1 (comma, joined lists), 6d, 6e and the inverted paragraph were added on 10 December 2026 after Neon's
    red-team (M1-RT-02); they are rules v2, measured on a fresh blind reading (reading 5).
    Rules v3 (10 December 2026, after the M1 and M2 verdicts; not measured on a held-out reading): (a) paragraphs
    from a quoted article; (b) withdrawn derogations (see the comments in the loop and `provisions`).
    A rule accepting every list in a UNTC entry that names no instrument was tried on 10 December 2026 and dropped:
    it took in articles of the Peruvian Constitution ("article 2 (9) and (24)").
    """
    # Square brackets are editorial insertions ("the [International] Covenant"): keep the words, drop the brackets.
    flat = re.sub(r"\s+", " ", PAGE_FURNITURE.sub(" ", text)).replace("[", "").replace("]", "")
    keep, drop = [], []
    prev_kept_end = None
    ends = [x.end() for x in SENT_END.finditer(flat)]

    def covenant_after(after: str) -> bool:
        return bool(re.match(r"\s*,?\s*(?:of|in|under)\s+(?:the\s+|that\s+|this\s+)?(?:said\s+|above\s+|aforementioned\s+|above-mentioned\s+|present\s+)?"
                             r"(?:International\s+)?(?:Covenant(?!\s+on\s+Economic)|Pact\b(?!\s+of\s+San))", after) or
                    re.match(r"\s*,?\s*\(?\s*(?:of\s+)?(?:the\s+)?ICCPR", after))

    lists = list(LIST.finditer(flat))
    joined = [False] * len(lists)  # rule 1 for a list joined by "," / "and" to a list followed by "of the Covenant"
    for i in range(len(lists) - 2, -1, -1):
        gap = flat[lists[i].end():lists[i + 1].start()]
        if re.fullmatch(r"\s*(?:,\s*and|,\s*or|,|and|or)\s*", gap) and \
                (covenant_after(flat[lists[i + 1].end():lists[i + 1].end() + 100]) or joined[i + 1]):
            joined[i] = True
    QUOTED = re.compile(r"\s*\.?\s*[-–—]+\s*[“\"]")
    prev_kept_quote = None  # index of the last kept list that opens a quotation of the article
    for idx, m in enumerate(lists):
        after = flat[m.end():m.end() + 100]
        k = bisect.bisect_right(ends, m.start())
        sent_start = max(ends[k - 1] if k else 0, m.start() - 600)
        clause_start = max(flat.rfind("; ", 0, m.start()) + 2, sent_start)
        sent_before = flat[clause_start:m.start()]
        near_before = flat[max(0, m.start() - 60):m.start()]
        items = re.findall(ITEM, m.group(1))
        ahead = CLAUSE_END.split(flat[m.end():m.end() + 120])[0]
        ahead_other = any(x.group("other") for x in _owner_instruments(ahead, m.end(), flat)[:1])
        if covenant_after(after):
            rule = "followed by 'of the Covenant'"
        elif joined[idx]:
            rule = "joined to a list followed by 'of the Covenant'"
        elif re.match(r"\s*(?:,\s*)?(?:of\b|thereof|ibid)", after) and not \
                re.match(r"\s*,?\s*of\s+(?:the\s+(?:aforementioned|said|above-mentioned|above|same|present)|that|this)\s+"
                         r"(?:treaty|instrument)", after):
            rule = None
        elif re.match(r"\s*:\s*“", after) and "•" in flat[max(0, m.start() - 4):m.start()]:
            rule = "bulleted quotation of the article"
        elif ahead_other:
            rule = None
        else:
            named = _owner_instruments(sent_before, clause_start, flat)
            if named:
                rule = "nearest instrument before it is the Covenant" if named[-1].group("cov") else None
            elif prev_kept_end is not None and prev_kept_end >= sent_start:
                rule = "continues a Covenant list in the same sentence"
            elif re.search(r"[Dd]erogat\w*\s+(?:from|of|in respect of)\s+(?:the\s+)?(?:provisions\s+of\s+)?(?:the\s+)?$",
                           near_before):
                rule = "follows 'derogation from'"
            elif re.search(r"[Cc]orrespond\w*\s+to\s+(?:the\s+)?$", near_before):
                rule = "follows 'corresponding to'"
            elif QUOTED.match(after) and prev_kept_quote == idx - 1 and \
                    flat.count("“", lists[idx - 1].end(), m.start()) == flat.count("”", lists[idx - 1].end(), m.start()) and \
                    not any(x.group("other") for x in INSTRUMENT.finditer(
                        re.sub(r"“[^”]*”", " ", flat[lists[idx - 1].end():m.start()]))) and \
                    m.start() - lists[idx - 1].end() < 2000:
                rule = "continues quoted Covenant articles"
            else:
                k2 = bisect.bisect_left(ends, m.end())
                rest = flat[m.end():ends[k2] if k2 < len(ends) else len(flat)]
                if re.search(r"\bderogated\b", rest) and not any(x.group("other") for x in INSTRUMENT.finditer(rest)):
                    rule = "its sentence says 'derogated' and names no instrument"
                else:
                    rule = None
        context = flat[max(0, m.start() - 150):m.end() + 100]
        if rule:
            prev_kept_end = m.end()
            prev_kept_quote = idx if QUOTED.match(after) else prev_kept_quote
        inverted = re.search(r"\b(?:paragraph|para\.?)\s+(\d{1,2})\s+of\s+$", flat[max(0, m.start() - 30):m.start()])
        # Rule v3 (a): a single article followed by a quotation of numbered paragraphs ("Article 12.- “1. Everyone
        # ...”") gives the paragraphs quoted (verdicts M1-CN-047, -054, -064).
        quoted_paras = None
        if len(items) == 1 and QUOTED.match(after):
            q0 = flat.index("“", m.end()) if "“" in flat[m.end():m.end() + 10] else flat.index('"', m.end())
            q1 = flat.find("”", q0 + 1)
            quote = flat[q0 + 1:q1 if q1 > 0 else q0 + 2000]
            quoted_paras = [int(x) for x in re.findall(r"(?:^|\s)(\d{1,2})\.\s+[A-Z]", quote)] or None
        # Rule v3 (b): a list whose sentence withdraws the derogation ("Derogation under ... Articles 3, 8(3) ... of
        # the Covenant ... is withdrawn"; "no need to continue derogation from ... Article 14 of the Covenant") is
        # marked; the marks are dropped in `provisions` when the notice keeps other provisions (verdicts M2-DN-08,
        # M2-DN-11). In a notice that only withdraws (a termination) they stay, as the packet rules ask.
        k3 = bisect.bisect_left(ends, m.end())
        sent = flat[sent_start:ends[k3] if k3 < len(ends) else len(flat)]
        withdrawn = bool(re.search(r"\bis withdrawn\b|\bare withdrawn\b|\bwithdraws? (?:its |the )?derogation\b|\bno (?:longer )?need to continue (?:the )?derogat", sent))
        for j, groups in enumerate(items):
            a = int(groups[0])
            paras = [int(x) for x in groups[1:] if x] or [None]
            if j == 0 and inverted and paras == [None]:
                paras = [int(inverted.group(1))]
            if quoted_paras and paras == [None]:
                paras = quoted_paras
            for p in paras:
                (keep if rule else drop).append({"article": a, "paragraph": p, "rule": rule, "context": context,
                                                 **({"withdrawn": True} if withdrawn else {})})
    return keep, drop


def provisions(ms: list[dict]) -> list[list]:
    # Rule v3 (b): mentions in a withdrawing sentence count only if the notice names nothing else.
    # An article withdrawn anywhere in the notice is dropped also where the notice only recalls it (C.N.171.2020).
    gone = {m["article"] for m in ms if m.get("withdrawn")}
    ms = [m for m in ms if m["article"] != 4]
    live = [m for m in ms if m["article"] not in gone] or ms
    return sorted({(m["article"], m["paragraph"] or 0) for m in live})


def main() -> int:
    untc = untc_entries()
    cns = cn_notices()
    for e in untc + cns:
        keep, drop = mentions(e["text"])
        e["mentions"] = keep
        e["excluded_mentions"] = drop
        e["provisions"] = [list(x) for x in provisions(keep)]
        e["mentions_article_4"] = any(m["article"] == 4 for m in keep)
    # Link each C.N. to the UNTC entry of the same State: same date if there is one, else the nearest within
    # 31 days; among several, the one whose text shares most word 4-grams. One UNTC entry serves one C.N.
    import unicodedata

    def norm(s: str) -> str:
        s = STATE_ALIASES.get((s or "").strip(), s or "")
        s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
        return re.sub(r"[^a-z]", "", s.lower())

    def grams(t: str) -> set:
        w = re.findall(r"[a-z0-9]+", t.lower())
        return {tuple(w[i:i + 4]) for i in range(len(w) - 3)}

    untc_by_state: dict[str, list[dict]] = {}
    for e in untc:
        untc_by_state.setdefault(norm(e["state"]), []).append(e)
    pairs = []
    for c in cns:
        c["untc_entry_by_date"], c["link_days"], c["link_overlap"] = None, None, None
        if not c["date"] or not c["state_header"]:
            continue
        cd = dt.date.fromisoformat(c["date"])
        cg = grams(c["text"])
        for e in untc_by_state.get(norm(c["state_header"]), []):
            days = abs((dt.date.fromisoformat(e["date"]) - cd).days)
            if days <= 31:
                eg = grams(e["text"])
                overlap = len(cg & eg) / max(1, min(len(cg), len(eg)))
                pairs.append((days > 0, -overlap, days, c["cn"], e["id"], overlap))
    used_c, used_e = set(), set()
    cn_by = {c["cn"]: c for c in cns}
    for same_day_first, _, days, cn, eid, overlap in sorted(pairs):
        if cn in used_c or eid in used_e or (days > 0 and overlap < 0.2):
            continue
        used_c.add(cn); used_e.add(eid)
        cn_by[cn].update(untc_entry_by_date=eid, link_days=days, link_overlap=round(overlap, 3))
    # The UNTC entry names its C.N. ("see depositary notification C.N.127.2020"): that is the link.
    for c in cns:
        c["untc_entry"] = None
    # When two UNTC entries cite the same C.N., the one whose date is nearer the C.N. date keeps the link;
    # the other is logged in citation_conflicts (an error of the UNTC page, to be read).
    citing: dict[str, list[dict]] = {}
    for e in untc:
        e["cites_cn"] = sorted(set(re.sub(r"\s+", "", x) for x in re.findall(r"C\.N\.\s?\d+\.\d{4}", e["text"])))
        for sym in e["cites_cn"]:
            citing.setdefault(sym, []).append(e)
    conflicts = []
    for sym, es in citing.items():
        if sym not in cn_by:
            continue
        c = cn_by[sym]
        cd = dt.date.fromisoformat(c["date"]) if c["date"] else None
        es = sorted(es, key=lambda e: abs((dt.date.fromisoformat(e["date"]) - cd).days) if cd else 0)
        c["untc_entry"], c["untc_state"] = es[0]["id"], es[0]["state"]
        for other in es[1:]:
            conflicts.append({"cn": sym, "cn_date": c["date"], "linked_entry": es[0]["id"],
                              "also_cited_by": other["id"], "state": other["state"], "entry_date": other["date"]})
    for c in cns:
        c["links_agree"] = c["untc_entry"] is not None and c["untc_entry"] == c.get("untc_entry_by_date")
    out = {
        "untc_html": str(UNTC_HTML),
        "untc_html_sha256": hashlib.sha256(UNTC_HTML.read_bytes()).hexdigest(),
        "cn_dir": str(CN_DIR),
        "untc_entries": untc,
        "cn_notices": cns,
        "citation_conflicts": conflicts,
    }
    (ROOT / "data" / "derogations.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    linked = sum(1 for c in cns if c["untc_entry"])
    agree = sum(1 for c in cns if c["links_agree"])
    print(f"UNTC: {len(untc)} entries, {len({e['state'] for e in untc})} States, "
          f"{untc[0]['date'] if untc else ''}..; C.N.: {len(cns)} notices, {linked} cited by a UNTC entry; date/text match agrees for {agree}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
