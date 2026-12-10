import ICCPR.Register.Summary

/-!
# M2: article 4 in two registers

Register (a) is the text of article 4 (2) (M1: `nonDerogable`, `touch`). Register (b) is the Human Rights
Committee's reading in General Comment No. 29 (2001), paras. 8, 11 and 13 to 16: elements of other provisions that,
in the Committee's opinion, cannot be made subject to lawful derogation. Each entry carries its pin
(`data/m2/pins.json`) and says whether the General Comment names the article itself (`named`) or the article is
inferred by the coder from the wording (`named := false`; confirmed by the user, `../m2_draft/DECYZJE_M2.md` B1–B6).

Lean does not decide which register is right. It shows where they differ: which provisions, and which of the
1,612 notices in the M1 register name a provision on which the two registers disagree. A notice that names a
provision does not necessarily derogate from it (see M1, `WHAT_LEAN_PROVES.md`).
-/

namespace ICCPR.M2
open ICCPR ICCPR.Register

structure BEntry where
  prov : Prov
  /-- The whole provision is protected (`true`), or only an element of it (`false`). -/
  whole : Bool
  what : String
  pin : String
  /-- The General Comment names the article; `false`: the coder inferred it. -/
  named : Bool
  deriving Repr

/-- Granularity (Neon's M2-RT-06, confirmed by the user 10.12.2026): an entry for a whole article (`para := none`,
    e.g. 12 from ¶13(d), 9 from ¶13(b), 2 from ¶8) touches every paragraph of that article, so `touchB` marks 12 (2),
    9 (5) or 2 (2) as having a protected element; an entry for one paragraph (23 (4), 24 (1)) leaves the other
    paragraphs of the article unprotected. This over-approximation at article level is deliberate: GC 29 names the
    article, not the paragraph. -/
def registerB : List BEntry := [
  ⟨⟨10, none, none⟩, true, "humane treatment of persons deprived of their liberty", "GC29-13a", true⟩,
  ⟨⟨9, none, none⟩, false, "taking of hostages, abductions, unacknowledged detention", "GC29-13b", false⟩,
  ⟨⟨27, none, none⟩, false, "protection of minorities: elements respected in all circumstances", "GC29-13c", false⟩,
  ⟨⟨12, none, none⟩, false, "deportation or forcible transfer of population", "GC29-13d", true⟩,
  -- whole → element after the M2 verdict on M2-R4-42 (10.12.2026).
  ⟨⟨20, none, none⟩, false, "propaganda for war; advocacy of national, racial or religious hatred", "GC29-13e", true⟩,
  ⟨⟨2, some 3, none⟩, false, "an effective remedy", "GC29-14", true⟩,
  ⟨⟨14, none, none⟩, false, "a trial that may lead to the death penalty: all of articles 14 and 15", "GC29-15", true⟩,
  ⟨⟨9, some 1, none⟩, false, "arbitrary deprivations of liberty", "GC29-11", false⟩,
  ⟨⟨14, some 1, none⟩, false, "only a court of law may try and convict; fundamental requirements of fair trial", "GC29-16, GC29-11", false⟩,  -- ¶11 added after the verdict on M2-R4-37
  ⟨⟨14, some 2, none⟩, true, "presumption of innocence", "GC29-16, GC29-11", false⟩,
  ⟨⟨9, some 4, none⟩, true, "court decision without delay on the lawfulness of detention", "GC29-16", false⟩,
  -- GC 29, para. 8 (added 10.12.2026 while building packet_m2; it had been left out): elements of non-discrimination.
  ⟨⟨26, none, none⟩, false, "non-discrimination: elements or dimensions", "GC29-8", true⟩,
  ⟨⟨2, none, none⟩, false, "non-discrimination: elements or dimensions", "GC29-8", true⟩,
  ⟨⟨3, none, none⟩, false, "non-discrimination: elements or dimensions", "GC29-8", true⟩,
  ⟨⟨14, some 1, none⟩, false, "non-discrimination: elements or dimensions", "GC29-8", true⟩,
  ⟨⟨23, some 4, none⟩, false, "non-discrimination: elements or dimensions", "GC29-8", true⟩,
  ⟨⟨24, some 1, none⟩, false, "non-discrimination: elements or dimensions", "GC29-8", true⟩,
  ⟨⟨25, none, none⟩, false, "non-discrimination: elements or dimensions", "GC29-8", true⟩]

/-- How a provision stands under register (b). -/
inductive TouchB
  | listedA   -- listed in article 4 (2) (register (a)); register (b) keeps it
  | wholeB    -- not listed in 4 (2); register (b) protects the whole provision
  | elementB  -- not listed in 4 (2); register (b) protects an element of it, or of a paragraph inside it
  | partlyA   -- article 8 named without paragraph (as in M1)
  | unlisted  -- neither register protects it (renamed from `derogable`, M2-RT-10)
  deriving Repr, DecidableEq

def coversWhole (e : BEntry) (p : Prov) : Bool :=
  e.whole && e.prov.art == p.art && (e.prov.para == none || (p.para != none && e.prov.para == p.para))

def touchesElement (e : BEntry) (p : Prov) : Bool :=
  e.prov.art == p.art && (e.prov.para == none || p.para == none || e.prov.para == p.para)

/-- Register (b) with the two open choices as parameters (Neon's M2-RT-05):
    `inferred`: keep the entries the coder inferred (`named := false`, `DECYZJE_M2.md` B1–B6);
    `para8`: keep the entries from GC 29, para. 8 (`DECYZJE_M2.md` B7). -/
def registerBWith (inferred para8 : Bool) : List BEntry :=
  registerB.filter (fun e => (inferred || e.named) && (para8 || e.pin != "GC29-8"))

def touchBWith (inferred para8 : Bool) (p : Prov) : TouchB :=
  if touch p == .nonDerogable then .listedA
  else if (registerBWith inferred para8).any (coversWhole · p) then .wholeB
  else if (registerBWith inferred para8).any (touchesElement · p) then .elementB
  else if touch p == .partly then .partlyA
  else .unlisted

/-- Register (b) as coded: every entry, inferred ones and para. 8 included. -/
def touchB (p : Prov) : TouchB := touchBWith true true p

/-- Every register (b) entry points to an existing provision. -/
theorem registerB_exists : registerB.all (fun e => provExists covenant e.prov) = true := by decide

/-- Register (b) only adds: nothing listed in article 4 (2) is lost. -/
theorem registerB_keeps_a : nonDerogable.all (fun p => touchB p == .listedA) = true := by decide

/-- Where the registers part: four provisions not listed under (a); under (b) 10, 9 (4) and 14 (2) are protected
    whole and 20 as an element (since the verdict on M2-R4-42). -/
theorem sensitivity_whole :
    [⟨10, none, none⟩, ⟨20, none, none⟩, ⟨9, some 4, none⟩, ⟨14, some 2, none⟩].map (fun p => (touch p, touchB p)) =
      [(.unlisted, .wholeB), (.unlisted, .elementB), (.unlisted, .wholeB), (.unlisted, .wholeB)] := by decide

/-- The 53 articles named as a whole. (a): 6 listed, 1 partly, 46 not. (b): 1 more protected whole (10),
    11 with a protected element (2, 3, 9, 12, 14, 20, 23, 24, 25, 26, 27), article 8 partly, 34 with nothing protected.
    Article 20 is an element, not whole, since the verdict on M2-R4-42 (10.12.2026). -/
theorem articles_by_touchB :
    ((List.range' 1 53).filter (fun n => touchB ⟨n, none, none⟩ == .listedA)) = [6, 7, 11, 15, 16, 18] ∧
    ((List.range' 1 53).filter (fun n => touchB ⟨n, none, none⟩ == .wholeB)) = [10] ∧
    ((List.range' 1 53).filter (fun n => touchB ⟨n, none, none⟩ == .elementB)) = [2, 3, 9, 12, 14, 20, 23, 24, 25, 26, 27] ∧
    ((List.range' 1 53).filter (fun n => touchB ⟨n, none, none⟩ == .partlyA)) = [8] ∧
    ((List.range' 1 53).filter (fun n => touchB ⟨n, none, none⟩ == .unlisted)).length = 34 := by decide

/-- The same count under the other choices (Neon's M2-RT-05). Without the inferred entries, 9 and 27 lose their
    element (36 with nothing protected); without para. 8, 3, 23, 24, 25 and 26 do (39); without both, 41. -/
theorem articles_by_touchB_choices :
    ((List.range' 1 53).filter (fun n => touchBWith false true ⟨n, none, none⟩ == .elementB)) = [2, 3, 12, 14, 20, 23, 24, 25, 26] ∧
    ((List.range' 1 53).filter (fun n => touchBWith false true ⟨n, none, none⟩ == .unlisted)).length = 36 ∧
    ((List.range' 1 53).filter (fun n => touchBWith true false ⟨n, none, none⟩ == .elementB)) = [2, 9, 12, 14, 20, 27] ∧
    ((List.range' 1 53).filter (fun n => touchBWith true false ⟨n, none, none⟩ == .unlisted)).length = 39 ∧
    ((List.range' 1 53).filter (fun n => touchBWith false false ⟨n, none, none⟩ == .elementB)) = [2, 12, 14, 20] ∧
    ((List.range' 1 53).filter (fun n => touchBWith false false ⟨n, none, none⟩ == .unlisted)).length = 41 ∧
    ((List.range' 1 53).filter (fun n => touchBWith false false ⟨n, none, none⟩ == .wholeB)) = [10] := by decide

/-- Without the inferred entries, 9 (4) is protected by neither register and 14 (2) only as an element of
    article 14 (GC 29, para. 15); 10 stays protected whole and 20 as an element under every choice. -/
theorem sensitivity_whole_choices :
    [⟨10, none, none⟩, ⟨20, none, none⟩, ⟨9, some 4, none⟩, ⟨14, some 2, none⟩].map (touchBWith false true) =
      [.wholeB, .elementB, .unlisted, .elementB] ∧
    [⟨10, none, none⟩, ⟨20, none, none⟩, ⟨9, some 4, none⟩, ⟨14, some 2, none⟩].map (touchBWith true false) =
      [.wholeB, .elementB, .wholeB, .wholeB] := by decide

/-- Entries in register (b) whose article the General Comment itself names, and those the coder inferred. -/
theorem registerB_named :
    (registerB.filter (·.named)).map (·.prov) =
      [⟨10, none, none⟩, ⟨12, none, none⟩, ⟨20, none, none⟩, ⟨2, some 3, none⟩, ⟨14, none, none⟩,
       ⟨26, none, none⟩, ⟨2, none, none⟩, ⟨3, none, none⟩, ⟨14, some 1, none⟩, ⟨23, some 4, none⟩, ⟨24, some 1, none⟩,
       ⟨25, none, none⟩] ∧
    (registerB.filter (!·.named)).map (·.prov) =
      [⟨9, none, none⟩, ⟨27, none, none⟩, ⟨9, some 1, none⟩, ⟨14, some 1, none⟩, ⟨14, some 2, none⟩, ⟨9, some 4, none⟩] := by
  decide

/-! ## The notices -/

set_option maxRecDepth 100000

def allNotices : List Notice := untcAll ++ cnAll

/-- The notice names a provision that register (b) protects as a whole and register (a) does not. -/
def namesWholeB (n : Notice) : Bool := n.provs.any (fun p => touchB p == .wholeB)

/-- The notice names a provision that register (b) protects in part and register (a) does not. -/
def namesElementB (n : Notice) : Bool := n.provs.any (fun p => touchB p == .elementB)

/-- Exactly 5 notices name a provision that register (b) protects as a whole and register (a) does not
    (article 10): Türkiye (UNTC 901 and C.N. 20, 2 August 2016; C.N. 98, 8 August 2018) and the United Kingdom
    (UNTC 948, 17 May 1976; UNTC 949, 22 August 1984). Until the verdict on M2-R4-42 (article 20 an element) they
    were 8, with Ukraine (C.N. 282 and 283, 1 March 2022; C.N. 429, 17 April 2024). -/
theorem namesWholeB_exact :
    (allNotices.filter namesWholeB).map (fun n => (n.source, n.key)) =
      [(.untc, 901), (.untc, 948), (.untc, 949), (.cn, 20), (.cn, 98)] := by
  decide +kernel

/-- The 5 do not depend on the open choices: the same notices under all four (Neon's M2-RT-05). -/
theorem namesWholeB_choices :
    [(false, true), (true, false), (false, false)].all (fun (i, e) =>
      (allNotices.filter (fun n => n.provs.any (fun p => touchBWith i e p == .wholeB))).map (fun n => (n.source, n.key)) ==
        [(.untc, 901), (.untc, 948), (.untc, 949), (.cn, 20), (.cn, 98)]) = true := by
  decide +kernel

/-- One reader's reading (Claude, 10.12.2026), confirmed by the user in `DECYZJE_M2.md` C1–C7 (10.12.2026): of the 5, these derogate from
    the provision: Türkiye 2016 from article 10 (UNTC 901 = C.N. 20, the same act), the United Kingdom 1976 from
    10 (2) and 10 (3). The other two name it when recalling or terminating (United Kingdom 1984) a derogation.
    (Read when the set was 8: Ukraine 2022, C.N. 282 and 283, derogates from article 20, now an element.)
    The reader read only these notices, so no theorem is stated about them: "the reader's notices are among the 5"
    would be true by construction (the defect Neon found in M1, finding M1-RT-01). -/
def readerDerogatesWholeB : List (Source × Nat) := [(.untc, 901), (.cn, 20), (.untc, 948)]

/-- The element level does not discriminate: 776 of the 800 notices that name any provision name one in which
    register (b) protects an element (articles 2, 3, 9, 12, 14, 20, 23, 24, 25, 26, 27), from 45 States. Whether a measure reached the
    protected element is a question of fact and law (L4), which no flag answers. -/
theorem elementB_counts :
    (allNotices.filter namesElementB).length = 776 ∧
    (allNotices.filter (fun n => n.provs.length > 0)).length = 800 ∧
    ((allNotices.filter namesElementB).map (·.state)).eraseDups.length = 45 := by decide +kernel

/-- The element count under the other choices: para. 8 changes nothing at the level of notices (776, 45 States);
    without the inferred entries, 735 notices from 43 States. -/
theorem elementB_counts_choices :
    (allNotices.filter (fun n => n.provs.any (fun p => touchBWith true false p == .elementB))).length = 776 ∧
    (allNotices.filter (fun n => n.provs.any (fun p => touchBWith false true p == .elementB))).length = 735 ∧
    (allNotices.filter (fun n => n.provs.any (fun p => touchBWith false false p == .elementB))).length = 735 ∧
    (((allNotices.filter (fun n => n.provs.any (fun p => touchBWith false false p == .elementB))).map (·.state)).eraseDups.length
      = 43) := by decide +kernel

end ICCPR.M2
