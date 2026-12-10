# iccpr-lean

[![Lean 4.23.0](https://img.shields.io/badge/Lean-4.23.0-blue)](https://lean-lang.org) [![Verify Lean 4](https://github.com/lszoszk/iccpr-lean/actions/workflows/verify.yml/badge.svg)](https://github.com/lszoszk/iccpr-lean/actions/workflows/verify.yml) [![License: Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue.svg)](LICENSE) [![Interactive Explorer](https://img.shields.io/badge/Explorer-GitHub%20Pages-teal)](https://lszoszk.github.io/iccpr-lean/)

**Formalized structure, five-language authentic-text concordance, bilingual limitation clauses, and Article 4 derogation register of the International Covenant on Civil and Political Rights (ICCPR) in Lean 4 (zero Mathlib).**

- **Interactive web explorer:** [lszoszk.github.io/iccpr-lean/](https://lszoszk.github.io/iccpr-lean/) (static HTML in [`docs/`](docs/) — browse all 976 merged derogation notifications, the 53-article Register (a)/(b) matrix, English & French limitation clauses, and all 92 Lean theorems).
- **MCP integration:** The derogations register built here is also exposed as a read-only corpus in [lszoszk/mcp-unhrdb](https://github.com/lszoszk/mcp-unhrdb) alongside UNHRDB General Comments and UHRI Concluding Observations.

**Quick verify (any machine with Lean 4.23.0 via `elan`):**
```bash
lake build
python3 tools/verify_all.py --without-gate
```
This checks `M2/Data.lean` regeneration, static scan (0 `sorry`, 0 `native_decide`, 0 custom axioms), all **92 kernel-verified theorems** (91 zero-axiom, 1 standard `propext`), all **16 negative-control mutation fixtures**, and SHA-256 integrity of all 35 committed data files.

**M1c (10 December 2026).** Three changes, no M1 theorem changed:
- **Base text: the certified true copy (CTC).** The English wording is now that of the CTC, the copy of the authentic text deposited under article 53 (`../sources/ctc/`, pinned in `data_manifest.json`). The A/RES/2200(XXI) print stays as a variant layer: the 13 places where it differs are logged in `data/articles.json` (`ctc_variants`, with the page of each print). Two of them, 12 and 13 in `../l0_ctc/L0_REPORT.md`, are misprints of the CTC itself ("Secretary General" without hyphen, a missing full stop in article 51 (1)); they are kept as printed (decided by Łukasz Szoszkiewicz, 10 December 2026).
- **Five-text concordance of the structure** (`ICCPR/Concordance.lean`). The French, Russian and Spanish texts of the CTC have the English structure marker for marker (220 markers); the Chinese text has one more: article 25 opens with paragraph 一 (1) and no paragraph 2 follows. Lean compares the blind readings (`data/concordance.json`, two readers per language, identical) with `covenant`.
- **M2 merged** (`M2/`, `data/m2/`; it was `../m2_draft/`, now frozen): limitation clauses in English and French and register (b) of article 4 (General Comment No. 29). One `ICCPR/CheckAxioms.lean` audits all 92 theorems (49 M1, 43 M2); the 7 M2 fixtures are `ICCPR/M2*.lean.fixture`. What M2 proves is summarised in `WHAT_LEAN_PROVES.md` (item 8); the full description is `../m2_draft/README.md`, written before the merge, so its paths and its section on merging are out of date.

**What this is, in one paragraph.** The English text of the International Covenant on Civil and Political Rights is encoded as a tree (53 articles, 134 paragraphs, 40 lettered sub-paragraphs). Lean proves two things about it:
- all 41 internal cross-references point to provisions that exist;
- the list of non-derogable provisions typed by hand from article 4 (2) is exactly what the text says.

It also checks a register of 1,612 derogation notices (974 UNTC entries since 1976, 638 depositary notifications 2015–2026):
- every Covenant provision a notice names exists;
- every date is real and falls within the Covenant's life;
- the dates in the two depositary sources agree, except at the places listed, and every C.N. names the same State as the UNTC entry that cites it. Lean does not compare which articles the two sources name: UNTC entries are often abridged.

Lean does not decide whether any derogation was lawful. It does not decide what a provision means either. Naming a provision is not derogating from it.

Status: v0.1.0, 10 December 2026. Code licensed under [Apache License 2.0](LICENSE). Built with Lean 4.23.0, zero Mathlib. Verified automatically via [GitHub Actions CI](.github/workflows/verify.yml).

## What the register shows

- **15 notices name a provision listed in article 4 (2).** A blind second reader read each of them, and 280 other notices (295 of 1,612 in five readings). Only in the two below did the reader find a derogation from a listed provision. Lean checks that both are among the 15; the check would fail if the reader found one the extraction does not flag. It does not cover the 1,317 notices nobody read.
  - 13 of the 15 name it to say it is not derogated from, as context, or as a right restored;
  - 2 name article 18 inside a derogation: Ethiopia, C.N.243.2020 ("may involve a partial derogation", article 18 (3)), and Togo, C.N.151.2021 ("may affect … freedom of religion (article 18)", "temporary derogation").
  - These are flags for reading, not findings: article 18 (3) also allows ordinary limitations for public health.
- **The two depositary sources disagree in a few places** (`data_manifest.json`, `register`):
  - 19 C.N.s carry a date different from the UNTC entry that cites them (2 to 651 days);
  - 2 UNTC entries cite a C.N. that belongs to another entry (Ecuador, Aug. 2022; Trinidad and Tobago, Apr. 2026). These are logged in `data/derogations.json`; Lean does not check them;
  - 8 places on the UNTC page list a State's notices out of date order;
  - 1 C.N. is cited by no UNTC entry (Burkina Faso, C.N.136.2025).
- **Three dates are not plain dates.** Two C.N.s have none: C.N.179.2002 has no date line, and C.N.335.2026 prints a cut year ("17 August 202."). One UNTC entry (State of Palestine, U0876) has no date of receipt on the page; its date is the first in its text, 30 March 2020, the date C.N.127.2020 gives. Lean pins all three; the extractor stops on any new entry without a date header.
- **The pilot's C.N. folder had one file that is not about the Covenant** (C.N.426.2025, an inland-waterways agreement). It is excluded.

## Article 4 (2) tags

`touch` (`ICCPR/Article4.lean`) tags a provision `.nonDerogable` (listed in article 4 (2) or inside a listed provision), `.partly` (article 8 named without a paragraph) or `.unlisted` (not listed). Of the 53 articles named whole, 46 are `.unlisted`: 18 rights or guarantees (1, 2, 3, 9, 10, 12, 13, 14, 17, 19–27) and 28 provisions that are not rights a State could derogate from (4, 5, 28–53). The tag was `.derogable` until 10.12.2026; it was renamed because it suggested that articles 4, 5 or 28–53 may be derogated from (Neon's M2-RT-10).

## How good is the extraction?

The register lists the provisions a notice names in a Covenant context. Articles of constitutions, decrees, the ECHR, the ICESCR and similar instruments are excluded by context rules (`tools/extract_derogations.py`, docstring of `mentions`).

Five blind second readings (Claude Sonnet, from the notice texts only) measure the extraction. After each reading except the last, the rules were corrected, so only the last score is a held-out estimate. `tools/score_second_reading.py` rescores all five against the current extraction (`data/second_reading.json`).

| Reading | Notices | Use | Held-out score when read (precision / recall, articles) |
|---|---|---|---|
| 1 | 75 (all early flags + 40 random) | tuning, M1 | none |
| 2 | 40 random | held out in M1, then tuning | 1.000 / 0.747 |
| 3 | 60 random | held out in M1b, then tuning | 1.000 / 0.870 |
| 4 | 60 random | held out for rules v1, then superseded by rules v2 | 1.000 / 0.977 (128 of 131) |
| 5 | 60 random, drawn after rules v2 were frozen | **held out for rules v2** (rules v3 came after it) | **1.000 / 0.982** (108 of 110) |

In none of the five samples does the register credit the Covenant with an article of another instrument.

Rules v3 (10 December 2026, after the human verdicts on the M1 and M2 disputes; changed after reading 5, so not held out):
- a single article followed by a quotation of its numbered paragraphs ("Article 12.- “1. Everyone ...”") gives those paragraphs: C.N.310, 313 and 315.2017 (12 (1), 17 (1), 22 (1));
- articles in a sentence that withdraws the derogation ("... of the Covenant ... is withdrawn", "no need to continue derogation") are dropped when the notice still names other provisions; in a notice that only withdraws they stay. An article withdrawn anywhere in the notice (also "the Government withdraws its derogation from Article 21") is dropped even where the notice recalls it, unless nothing else remains. Changed: C.N.142.2024 (14 provisions to 5), C.N.618.2019 (art. 14 out), C.N.332.2026 (art. 9 out), C.N.171.2020 (art. 21 out; Neon's M2-AV-05). C.N.378.2021, which only withdraws article 21, keeps it.

Reading 5 scores the same under v3 (0.982). Reading 1 falls from 1.000 to 0.969 recall: its reader counted the withdrawn articles of C.N.142.2024 and C.N.618.2019 as derogated, which the verdicts reject.

Rules added in M1b (10 December 2026):
- "the Pact";
- descriptions in brackets ("article 12 (liberty of movement)");
- lists separated by semicolons;
- "17.1";
- "of that treaty";
- "the [International] Covenant";
- "derogation from articles …" and "corresponding to articles …" with no instrument named;
- a numbered decree introduced by "under" or "pursuant to" counts as the legal basis, not the owner of the articles;
- sentence ends that skip "No. 455";
- a list that continues a Covenant list in the same sentence.

Every decision these rules changed across the whole register (about 120 passages) was read before reading 4. The reading found two errors, both fixed:
- article 12 (2) (c) of the ICESCR taken as the Covenant's;
- "article 21 (…) of the aforementioned treaty" lost.

Rules v2 (10 December 2026, after Neon's red-team, finding M1-RT-02):
- "of the Covenant" after a comma ("article 17, paragraph 1, of the Covenant");
- a list joined by a comma or "and" to a list followed by "of the Covenant" ("paragraph 3 of Article 2 and Articles 9 and 14 of the International Covenant");
- "paragraph 3 of Article 2" and "para 3 of Article 2" as 2 (3);
- a quoted article ("Article 17.- “1. No one …") right after a quoted Covenant article;
- a sentence that says "derogated" and names no instrument ("the rights protected by Articles 9 and 14 as previously advised, continue to be derogated").

These rules changed 13 notices across the whole register: 19 provisions added, none removed. Every change was read. The rules were then frozen (SHA-256 of the extractor recorded) and reading 5 was drawn from notices not read before.

Known misses:
- reading 5: "articles 12, paragraph 1; 17, with regard to the inviolability of correspondence; 19 and 21" (UNTC, Panama, 1987): 19 and 21 lost after a description without brackets. Not fixed, because reading 5 is held out;
- "19 (paragraphs 2, 21 and 22)" on the UNTC page for Poland, read as article 19 only (a typo of the page).

Lean's check that every named provision exists caught 4 extraction errors during the build:
- "Article 615 of the CPC" read as article 61;
- "article 19, paragraph 2 and 21" read as 19 (21);
- articles of the Constitution of El Salvador;
- article "19 paragraph 26" of the Constitution of Chile.

## Layout

| Path | Content |
|---|---|
| `ICCPR/Basic.lean` | Types (`Prov`, `Article`), `provExists`, dates as `yyyymmdd` |
| `ICCPR/Text.lean` | Generated: the tree of 53 articles, with counts and Parts I–VI |
| `ICCPR/References.lean` | Generated: 41 internal references; all resolve |
| `ICCPR/Article4.lean` | Hand-written: the list of article 4 (2), proved equal to the text; `touch` (listed / partly / not) |
| `ICCPR/RegisterTypes.lean` | `Notice`, `noticeOk`, `namesListed`, `outOfOrder`, day arithmetic |
| `ICCPR/Register/` | Generated: 1,612 notices in shards, each shard proved `noticeOk`; `Summary.lean` with the cross-source theorems |
| `ICCPR/Labels.lean` | Generated: State and C.N. labels for reading (not used in proofs) |
| `ICCPR/NegativeControls.lean` | 11 records built to break a check, proved rejected |
| `ICCPR/Concordance.lean` | Generated: the structure read in the FR, RU, ES and ZH texts of the CTC, compared with the English |
| `M2/` | Limitation clauses (`Clauses`, generated `Data`, `Theorems`) and register (b) (`RegisterB`), merged from `../m2_draft/` |
| `ICCPR/*.lean.fixture` | 16 mutations that `verify_all.py` and the gate require Lean to reject, each with the error named in its `-- EXPECT_ERROR:` line. 9 of M1: a broken reference, 8 (3) added to article 4 (2), `touch`, an impossible date, the C.N. dates, the reader check, a missing paragraph, and two for the concordance (Chinese without 一 in article 25; French items moved). 7 of M2 (`M2*`) |
| `tools/` | `extract_text.py`, `extract_refs.py`, `extract_derogations.py`, `score_second_reading.py`, `extract_concordance.py`, `generate_lean.py`, `gen_m2.py`, `fr_check.py`, `verify_all.py`; for the cross-check with Neon: `build_packet_m1.py`, `blind_copy_m1.py`, `export_claude_m1.py`, `repin_quotes.py`, `build_packet_m1c.py` (packets in `../packet_m1/`, `../packet_m2/`, `../packet_m1c/`) |
| `data/` | Extracted JSON (`articles.json` with `ctc_variants`, `internal_refs.json`, `derogations.json`, `concordance.json`); the five second readings (answers, keys, scores in `second_reading.json`); `m2/`: the M2 coding, French text and readings, GC 29, pins, French page images |

## Reproduce

```bash
python3 tools/extract_text.py
python3 tools/extract_refs.py
python3 tools/extract_concordance.py
python3 tools/extract_derogations.py
python3 tools/score_second_reading.py
python3 tools/gen_m2.py
python3 tools/generate_lean.py
lake build
python3 tools/verify_all.py
```

`verify_all.py` checks `M2/Data.lean` regeneration, static scan, all 92 theorem axioms, all 16 mutation fixtures, and SHA-256 checksums of all 35 committed data files in `data/` and `data/m2/`. In a standalone checkout without the raw external archives (Travaux JSON, UNTC HTML, 638 C.N. PDFs, CTC PDF, `l0_ctc/`), run `python3 tools/verify_all.py --without-gate` (as [GitHub Actions CI](.github/workflows/verify.yml) does): every committed file is verified and external archives are reported explicitly as `PROVENANCE NOT CHECKED`. With the full local workspace and `../crosscheck/lean_gate.py`, plain `python3 tools/verify_all.py` enforces `--require-sources` across all 702 files.

The extractors read sources outside this folder:
- the checked Covenant text in the Travaux project (set `ICCPR_COVENANT_JSON` for another copy);
- the UNTC page and the C.N. PDFs in `vclt-interpreter/sources/untc/` (set `ICCPR_UNTC_SOURCES`);
- the certified true copy, `../sources/ctc/` (read by `fr_check.py`; set `CTC_PDF`);
- the structure readings and their scoring code in `../l0_ctc/` (read by `extract_concordance.py`).

Their SHA-256 values are in `data_manifest.json`. Without them, `lake build` still runs on the committed data; `verify_all.py --without-gate` reports the missing ones as PROVENANCE NOT CHECKED, and the gate (with `--require-sources`, as `verify_all.py` runs it) fails.

## Sources and corrections

- **Covenant text:** A/RES/2200(XXI), annex, UN printed text, OCR checked by two readers (October 2026), turned into the CTC wording by 13 logged replacements (M1c).
  - One layout correction: in article 41 (1) (h), items (i) and (ii) were on one line. The words are unchanged, and the correction is logged in `data/articles.json`.
  - The comparison with the certified true copy (English) was done on 10 December 2026 from the page images, by two blind readers covering every line (`../l0_ctc/L0_REPORT.md`). The structure is identical. The wording differs in 13 places. Since M1c the text follows the CTC there, and the A/RES reading is kept in `ctc_variants`.
- **Internal references:** extracted by pattern and checked against a hand-read list.
  - The first hand-read list differed in 6 places; reading the paragraphs settled all 6 in favour of the extraction.
  - Not covered: anaphora without numbers ("above-mentioned rights" in 12 (3), "the preceding articles of this part" in 32 (2)).
- **Authorship:** drafted by Claude (Anthropic) in a Claude Code session on 10 December 2026, at Łukasz Szoszkiewicz's request. Second readings by Claude Sonnet subagents; red-team by Neon (Gemini). Łukasz Szoszkiewicz adjudicated the disputed items and made the decisions recorded here; the project as a whole has not been reviewed line by line by a person.

Not yet covered: the wording of the Russian, Spanish and Chinese texts (read for the clauses in `../m1c_prep/`, not encoded), and reservations and objections.

## License & Citation

Code: [Apache License 2.0](LICENSE). Primary UN treaty texts, General Comments, UNTC records and Depositary Notifications remain UN public documents.

> Szoszkiewicz, Ł. (2026). *iccpr-lean: Formalized structure, five-language concordance, limitation clauses, and Article 4 derogation register of the ICCPR in Lean 4* (Version 0.1.0) [Computer software]. https://github.com/lszoszk/iccpr-lean

Machine-readable citation metadata is in [`CITATION.cff`](CITATION.cff).
