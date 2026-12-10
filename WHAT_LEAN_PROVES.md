# What Lean proves here (M1, M1c, M2), and what it does not

## Proved by the Lean kernel

No `sorry` or `native_decide`. 92 theorems (49 M1, 43 M2); 91 use no axioms, one uses the standard `propext`. Updated 10 December 2026, after M1c.

1. **Shape of the text** (`Text.lean`):
   - articles 1–53, in order;
   - 134 paragraphs and 40 lettered sub-paragraphs;
   - Parts I–VI hold 1, 4, 22, 18, 2 and 6 articles.
   - These numbers restate the extractor's output. The extractor itself stops if paragraph numbers or letters are not consecutive.
2. **Internal cross-references** (`References.lean`): all 41 point to an existing article, paragraph or sub-paragraph, and every place they occur is itself an existing provision (a roman item such as "(i)" is dropped).
3. **Article 4 (2)** (`Article4.lean`):
   - the hand-typed list (6, 7, 8 (1), 8 (2), 11, 15, 16, 18) equals what the extractor reads in the text;
   - all of them exist;
   - `touch` sorts any provision: listed, partly (article 8 without paragraph), or not listed;
   - of the 53 articles named as a whole: 6 listed, 1 partly, 46 not.
4. **Derogation register** (`Register/`):
   - every one of the 1,612 notices names only existing provisions and a State of the UNTC list;
   - every date is a real date between 23 March 1976 and the snapshot (6 October 2026);
   - only a C.N. may lack a date, and exactly two do (`cn_date_not_stated`: C.N.179.2002, no date line; C.N.335.2026, year cut to "202.");
   - exactly one UNTC entry has its date from the text, not from a date-of-receipt header (`untc_dateFromText`: State of Palestine, U0876).
5. **Cross-source checks** (`Register/Summary.lean`). The exact lists below are restated: any new disagreement fails the build.
   - the 15 notices that name a listed provision;
   - the 8 places where the UNTC page goes back in time within a State;
   - the 19 C.N.s whose date differs from the UNTC entry that cites them, with the number of days.
   - `cn_linkDate_faithful`: each linked C.N. carries its UNTC entry's date.
   - `cn_unlinked`: exactly one C.N. is cited by no UNTC entry (C.N.136.2025).
   - `cn_state_agrees`: every C.N. header names a State of the UNTC list, and the same State as the UNTC entry that cites it.
   - `flagged_all_read`, `read_count`: a blind reader read all 15 flagged notices, among 295 read in five readings.
   - `reader_within_flagged`: among those 295, the notices where the reader found a derogation from a listed provision (two) are among the 15 the extraction flags. Built from every answer, so it can fail (fixture `BrokenReader`). It says nothing about the 1,317 notices nobody read.
   - Not checked in Lean: the 2 UNTC citation conflicts (logged in `data/derogations.json`) and whether the two sources name the same articles (UNTC entries are often abridged).
6. **Negative controls** (`NegativeControls.lean`): 11 records built to break one rule each are rejected. Examples:
   - no article 54, no article 8 (4), no 41 (1) (i);
   - a "article 61" from a code of criminal procedure;
   - 29 February 2023, year 0, a date before entry into force, a date after the snapshot;
   - a notice with no State;
   - 8 (3) is not listed.
7. **Five authentic texts, structure** (`Concordance.lean`, M1c): the structure markers read blind in the French, Russian and Spanish texts of the certified true copy equal the English structure, marker for marker and in place (220: parts, articles, paragraphs, sub-paragraphs, items); the Chinese text has one more, paragraph 一 at the start of article 25, with no paragraph 2. The readings are data (two readers per language, identical); Lean compares them with `covenant`.
8. **M2** (`M2/`): the six limitation clauses as worded in English and French (every phrase checked verbatim by offset), what their wording shows (purposes, legality words, necessity, "democratic society", closed lists), the readings the user chose (A1–A6) kept apart from the wording results, and register (b) of article 4 from General Comment No. 29 compared with register (a) over the 1,612 notices. Details: `../m2_draft/README.md` (written before the merge; paths there are those of `m2_draft/`).
9. **Mutations** (`ICCPR/*.lean.fixture`): 16 statements of a check the wrong way round (9 for M1, including two for the concordance; 7 for M2, `M2*`). Each must fail with exactly one error, the one named in its `-- EXPECT_ERROR:` line, not with any other error.

## Not proved: rests on extraction and reading

- **What a notice says.** The register records provisions *named* in a Covenant context, found by pattern and context rules. Blind second reading of 60 notices held out for rules v2 (reading 5): precision 1.000, recall 0.982 (article level); rules v3 came after it and left that score unchanged. A notice may name an article to say it is *not* derogated from. Only reading tells which.
- **The two article 18 flags** (Ethiopia, Togo) come from one reader's classification and from the quoted text. Whether they are derogations or limitations under 18 (3) is a legal judgment (L4).
- **Text fidelity.** Since M1c the English wording is that of the certified true copy (CTC): the A/RES/2200(XXI) print with the 13 differences found on the CTC page images (`../l0_ctc/L0_REPORT.md`), each logged in `data/articles.json` (`ctc_variants`); two CTC misprints in article 51 (1) are kept as printed (the user's decision). The wording comes from two blind readings and an image check, not from Lean. Of the other four texts, Lean holds the structure of all four and the wording of the six French limitation clauses; the Russian, Spanish and Chinese wording is not encoded (`../m1c_prep/`).
- **The Committee's reading.** Register (b) records what General Comment No. 29 names, with pins; whether the Committee is right, and the elements the coder inferred (confirmed by the user), are not proved. In M1, "listed" means listed in the text of article 4 (2).
- **Lawfulness.** Lean decides nothing about whether a derogation was necessary, proportionate or lawful.
