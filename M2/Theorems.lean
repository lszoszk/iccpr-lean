import M2.Data

/-!
# M2: what the wording of the limitation clauses shows

Every statement here is about wording (English and French text of the certified true copy; in these paragraphs
the A/RES/2200(XXI) print has the same English words). None says what a word means. Where a result depends
on a choice of reading, the choice is a `Bool` parameter and both values are stated.
-/

namespace ICCPR.M2
open ICCPR

set_option maxRecDepth 10000

/-! ## The data is faithful -/

/-- Every recorded phrase is a literal piece of the English or French text of its clause. -/
theorem clauses_verbatim : clauses.all Clause.verbatim = true := by decide +kernel

/-- Every clause and every provision it limits exists in the Covenant. -/
theorem clauses_exist :
    clauses.all (fun c => provExists covenant c.prov && c.targets.all (fun t => provExists covenant t.1)) = true := by
  decide

/-! ## Purposes -/

def withPurpose (r : Bool) (q : Purpose) : List Prov :=
  (clauses.filter (fun c => c.purposes.any (fun t => t.purpose.read r == q))).map (·.prov)

/-- National security is a purpose in 12 (3), 14 (1), 19 (3), 21 and 22 (2), and not in 18 (3), whichever way
    18 (3) is read. Matches General Comment No. 22, para. 8 (pin `GC22-8`). -/
theorem nationalSecurity_where (r : Bool) :
    withPurpose r .nationalSecurity =
      [⟨12, some 3, none⟩, ⟨14, some 1, none⟩, ⟨19, some 3, none⟩, ⟨21, none, none⟩, ⟨22, some 2, none⟩] := by
  cases r <;> decide

/-- Public safety is a purpose only in 18 (3), 21 and 22 (2). -/
theorem publicSafety_where (r : Bool) :
    withPurpose r .publicSafety = [⟨18, some 3, none⟩, ⟨21, none, none⟩, ⟨22, some 2, none⟩] := by
  cases r <;> decide

def purposeSet (r : Bool) (c : Clause) : List Purpose := c.purposes.map (·.purpose.read r)

def sameSet (a b : List Purpose) : Bool := a.all (b.contains ·) && b.all (a.contains ·)

/-- Sensitivity to the reading of 18 (3). If "public" extends to "order" and "health", the purposes of 18 (3)
    are exactly those of article 21 without national security; if it does not, they are not. -/
theorem art18_3_reading_sensitivity :
    sameSet (.nationalSecurity :: purposeSet true c18_3) (purposeSet true c21) = true ∧
    sameSet (.nationalSecurity :: purposeSet false c18_3) (purposeSet false c21) = false := by decide

/-- Articles 21 and 22 (2) name the same purposes; 19 (3) names those of 12 (3) and reputations of others
    (decision A5: its own purpose). -/
theorem same_purposes (r : Bool) :
    sameSet (purposeSet r c21) (purposeSet r c22_2) = true ∧
    sameSet (.reputationsOfOthers :: purposeSet r c12_3) (purposeSet r c19_3) = true ∧
    sameSet (purposeSet r c12_3) (purposeSet r c19_3) = false := by
  cases r <;> decide

def term? (c : Clause) (q : Purpose) : Option Term := c.purposes.find? (·.purpose == q)

/-- Rights of others: only 18 (3) says "fundamental" (French "fondamentaux"). Reputations of others, its own
    purpose since decision A5, is named only in 19 (3) (French "réputation"). -/
theorem rightsOfOthers_wording :
    (clauses.filter (fun c => (term? c .rightsOfOthers).any (fun t => occurs "fundamental" t.en))).map (·.prov)
      = [⟨18, some 3, none⟩] ∧
    (clauses.filter (fun c => (term? c .rightsOfOthers).any (fun t => occurs "fondamentaux" t.fr))).map (·.prov)
      = [⟨18, some 3, none⟩] ∧
    (clauses.filter (fun c => (term? c .reputationsOfOthers).any (fun t => occurs "reputations" t.en))).map (·.prov)
      = [⟨19, some 3, none⟩] ∧
    (clauses.filter (fun c => (term? c .reputationsOfOthers).any (fun t => occurs "réputation" t.fr))).map (·.prov)
      = [⟨19, some 3, none⟩] := by decide +kernel

/-! ## English and French side by side (article 33 VCLT, wording only) -/

/-- Group the clauses by the wording of one element, in order of first appearance. -/
def groupBy (f : Clause → Option Phrase) : List (String × List Prov) :=
  let keys := (clauses.filterMap (fun c => (f c).map (·.1))).eraseDups
  keys.map (fun k => (k, (clauses.filter (fun c => (f c).map (·.1) == some k)).map (·.prov)))

/-- The legality words group the clauses differently in the two languages. English: "provided by law" in 12 (3)
    and 19 (3), "prescribed by law" in 18 (3) and 22 (2). French: "prévues par la loi" in 12 (3), 18 (3) and
    22 (2), "expressément fixées par la loi" in 19 (3). Article 21 stands alone in both. 14 (1) has none. -/
theorem legality_groups :
    groupBy (·.legalityEn) =
      [("provided by law", [⟨12, some 3, none⟩, ⟨19, some 3, none⟩]),
       ("prescribed by law", [⟨18, some 3, none⟩, ⟨22, some 2, none⟩]),
       ("in conformity with the law", [⟨21, none, none⟩])] ∧
    groupBy (·.legalityFr) =
      [("prévues par la loi", [⟨12, some 3, none⟩, ⟨18, some 3, none⟩, ⟨22, some 2, none⟩]),
       ("expressément fixées par la loi", [⟨19, some 3, none⟩]),
       ("imposées conformément à la loi", [⟨21, none, none⟩])] := by decide +kernel

/-- So no distinction between "provided by law" and "prescribed by law" is carried by the French text: 12 (3)
    and 18 (3) differ in English and agree in French; 12 (3) and 19 (3) agree in English and differ in French. -/
theorem legality_en_fr_cross :
    (c12_3.legalityEn.map (·.1) == c18_3.legalityEn.map (·.1)) = false ∧
    (c12_3.legalityFr.map (·.1) == c18_3.legalityFr.map (·.1)) = true ∧
    (c12_3.legalityEn.map (·.1) == c19_3.legalityEn.map (·.1)) = true ∧
    (c12_3.legalityFr.map (·.1) == c19_3.legalityFr.map (·.1)) = false := by decide +kernel

/-- Public safety: English says "public safety" in 18 (3), 21 and 22 (2). French says "la sûreté publique" in 21
    and 22 (2), but "la sécurité" in 18 (3): the noun French uses for "national security" ("la sécurité
    nationale") in every clause that names it. -/
theorem publicSafety_french :
    (term? c18_3 .publicSafety).map (·.fr) = some "la sécurité" ∧
    (term? c21 .publicSafety).map (·.fr) = some "la sûreté publique" ∧
    (term? c22_2 .publicSafety).map (·.fr) = some "la sûreté publique" ∧
    clauses.all (fun c => (term? c .nationalSecurity).all (·.fr == "la sécurité nationale")) = true ∧
    isPrefixL "la sécurité".toList "la sécurité nationale".toList = true := by decide +kernel

/-- Morals: one English word, three French ones. "la moralité" with the plural "publiques", which covers health
    and morals together (so the term cites the whole phrase, `publiques_shared`), in 12 (3), 19 (3), 21, 22 (2);
    "bonnes moeurs" in 14 (1); "la morale" in 18 (3). -/
theorem morals_wording :
    clauses.filterMap (fun c => (term? c .morals).map (fun t => (c.prov, t.en, t.fr))) =
      [(⟨12, some 3, none⟩, "morals", "la santé ou la moralité publiques"), (⟨14, some 1, none⟩, "morals", "bonnes moeurs"),
       (⟨18, some 3, none⟩, "morals", "la morale"), (⟨19, some 3, none⟩, "morals", "de la santé ou de la moralité publiques"),
       (⟨21, none, none⟩, "morals", "la santé ou la moralité publiques"), (⟨22, some 2, none⟩, "morals", "la santé ou la moralité publiques")] := by
  decide +kernel

/-- "In a democratic society" / "dans une société démocratique": 14 (1), 21 and 22 (2) only, in both languages. -/
theorem democratic_where :
    (clauses.filter (·.democraticEn.isSome)).map (·.prov) = [⟨14, some 1, none⟩, ⟨21, none, none⟩, ⟨22, some 2, none⟩] ∧
    (clauses.filter (·.democraticFr.isSome)).map (·.prov) = [⟨14, some 1, none⟩, ⟨21, none, none⟩, ⟨22, some 2, none⟩] := by
  decide

/-- Exclusive wording, searched in the whole paragraph text (not in a chosen phrase): does it contain "only",
    "except" or "other than" (English), "seul" or " que " (French)? Every English text does; every French text
    does except 19 (3). So 19 (3) is the one clause whose English closes the list ("these shall only be such as")
    and whose French has no word of exclusivity ("qui doivent toutefois être expressément fixées par la loi").
    14 (1) is true in both languages only by accident of the search: its "except" belongs to the sentence on
    judgments and its " que " to "à ce que sa cause soit entendue"; its exclusion grounds have no closing word.
    This is a fact about wording only. The readings chosen (A3, A4) are in `closedList` below. -/
theorem exclusive_wording :
    clauses.map (fun c => (c.prov, occurs "only" c.textEn || occurs "except" c.textEn || occurs "other than" c.textEn)) =
      [(⟨12, some 3, none⟩, true), (⟨14, some 1, none⟩, true), (⟨18, some 3, none⟩, true), (⟨19, some 3, none⟩, true),
       (⟨21, none, none⟩, true), (⟨22, some 2, none⟩, true)] ∧
    clauses.map (fun c => (c.prov, occurs "seul" c.textFr || occurs " que " c.textFr)) =
      [(⟨12, some 3, none⟩, true), (⟨14, some 1, none⟩, true), (⟨18, some 3, none⟩, true), (⟨19, some 3, none⟩, false),
       (⟨21, none, none⟩, true), (⟨22, some 2, none⟩, true)] := by decide +kernel

/-! ## Readings chosen by the user (`DECYZJE_M2.md`, 10.12.2026)

Decisions, not facts about wording: each is a definition, and the theorems show what follows from it. -/

/-- A1: in 18 (3) "public" extends to "order" and "health". -/
def publicExtends : Bool := true

/-- Under reading A1, 18 (3) names the purposes of article 21 without national security
    (the other reading is kept in `art18_3_reading_sensitivity`). -/
theorem art18_3_chosen :
    sameSet (.nationalSecurity :: purposeSet publicExtends c18_3) (purposeSet publicExtends c21) = true := by decide

/-- Neon's M2-RT-01 (recommendation accepted 10.12.2026): in 18 (3) the two authentic texts qualify different
    nouns as public. English: "public safety, order, health" ("public" on safety only); French: "de la sécurité, de
    l'ordre et de la santé publique" (feminine singular "publique" on health only). A1 (`publicExtends`) is kept as
    a reconciliation of the two texts under VCLT article 33 (4), not as what either text says alone. -/
theorem art18_3_languages_differ :
    c18_3.purposes.map (fun t => occurs "public" t.en) = [true, false, false, false, false] ∧
    c18_3.purposes.map (fun t => occurs "publique" t.fr) = [false, false, true, false, false] := by decide

/-- Neon's M2-RT-11 (accepted 10.12.2026): in 12 (3), 19 (3), 21 and 22 (2) the French plural "publiques" qualifies
    both "la santé" and "la moralité", so both terms cite the whole phrase. -/
theorem publiques_shared :
    [c12_3, c19_3, c21, c22_2].all (fun c =>
      (c.purposes.filter (fun t => t.purpose == .publicHealth || t.purpose == .morals)).all
        (fun t => occurs "la moralité publiques" t.fr)) = true := by decide

/-- A2 and manual item 2: "in a democratic society" qualifies every purpose of a clause that says it (in 14 (1) the
    three grounds of A2, not only national security, and by item 2 the other two as well). -/
def democraticCovers (c : Clause) : List Purpose := if c.democraticEn.isSome then purposeSet publicExtends c else []

theorem democratic_covers_14_1 :
    democraticCovers c14_1 = purposeSet publicExtends c14_1 ∧
    (democraticCovers c14_1).contains .morals ∧ (democraticCovers c14_1).contains .nationalSecurity ∧
    (democraticCovers c14_1).contains .publicOrder := by decide

/-- A3: the list of grounds in 14 (1) is closed, though no word closes it. A4: the list in 19 (3) is closed in
    French as in English, though the French has no word of exclusivity. -/
def closedByDecision : List Prov := [⟨14, some 1, none⟩]

/-  Item 2 of the manual list (Neon's M2-RT-02): in 14 (1) "strictly necessary" and "in a democratic society" are
    recorded for the whole clause, as `Clause` stores them. The user's decision (10.12.2026) keeps that: the
    requirements apply to every ground of exclusion, not only to the third branch ("interests of justice"). -/

/-- Closed in both languages: by closing words in English and French, or by decision (A3). For French 19 (3) the
    closing phrase "qui doivent toutefois être" has no word of exclusivity (`exclusive_wording`); A4 reads it as closed. -/
def closedList (c : Clause) : Bool := (c.closureEn.isSome && c.closureFr.isSome) || closedByDecision.contains c.prov

/-- Every list of purposes is closed; only 14 (1) is closed by decision rather than by its closing words. -/
theorem all_lists_closed :
    clauses.all closedList = true ∧
    (clauses.filter (·.closureEn.isNone)).map (·.prov) = closedByDecision ∧
    (clauses.filter (·.closureFr.isNone)).map (·.prov) = closedByDecision := by decide

/-! ## What no clause limits -/

def limitedBy (p : Prov) : List Prov := (clauses.filter (fun c => c.targets.any (·.1 == p))).map (·.prov)

/-- What the Committee says may not be limited at all, with pins (`data/m2/pins.json`). -/
def committeeUnconditional : List (Prov × String × String) :=
  [(⟨18, some 1, none⟩, "freedom of thought, conscience; to have or adopt a religion or belief", "GC22-3"),
   (⟨18, some 2, none⟩, "freedom from coercion", "GC22-8-coercion"),
   (⟨18, some 4, none⟩, "liberty of parents and guardians: religious and moral education", "GC22-8-coercion"),
   (⟨19, some 1, none⟩, "to hold opinions without interference", "GC22-3, GC34-9")]

/-- None of the six encoded limitation clauses (12 (3), 14 (1), 18 (3), 19 (3), 21, 22 (2), with targets coded by
    hand in `data/m2/clauses_claude.json`) targets 18 (2), 18 (4) or 19 (1); of them, only 18 (3) touches 18 (1), and only
    its "manifest" element, the element the Committee leaves out. This agrees with the Committee's list. Lean does not
    read the text of 18 (2), 18 (4) or 19 (1), nor show that the six are all the limits in the Covenant: qualifiers
    inside other articles (13: "compelling reasons of national security"; 25: "unreasonable restrictions") are not
    encoded as clauses (Neon's M2-RT-07). -/
theorem unconditional_text_agrees :
    committeeUnconditional.all (fun e => limitedBy e.1 == [] || e.1 == ⟨18, some 1, none⟩) = true ∧
    limitedBy ⟨18, some 1, none⟩ = [⟨18, some 3, none⟩] ∧
    c18_3.targets = [(⟨18, some 1, none⟩, some "manifest")] ∧
    occurs "Freedom to manifest" c18_3.textEn = true := by decide +kernel

/-! ## The "arbitrary / unlawful" pattern -/

/-- Typed by hand: the provisions whose English text says "arbitrary" or "arbitrarily". -/
def arbitraryHand : List Prov := [⟨6, some 1, none⟩, ⟨9, some 1, none⟩, ⟨12, some 4, none⟩, ⟨17, some 1, none⟩]

/-- The hand list equals what the extractor found. The extractor is Python (`tools/gen_m2.py`, a regex over
    `data/articles.json`), and only its result is written into `M2/Data.lean`: Lean compares two lists,
    it does not scan the text (Neon's M2-RT-03). -/
theorem arbitrary_eq_text : extractedArbitrary = arbitraryHand := by decide

/-- The extractor (Python, as above) found "unlawful" in 9 (5) once and in 17 (1) twice ("unlawful interference",
    "unlawful attacks"). -/
theorem unlawful_eq_text :
    extractedUnlawful = [⟨9, some 5, none⟩, ⟨17, some 1, none⟩, ⟨17, some 1, none⟩] := by decide

/-- Of the four "arbitrary" provisions, only 6 (1) is listed in article 4 (2). -/
theorem arbitrary_and_article4 :
    arbitraryHand.map touch = [.nonDerogable, .unlisted, .unlisted, .unlisted] := by decide

/-- Of the six provisions holding a limitation clause, only 18 (3) lies inside an article listed in 4 (2). -/
theorem clauses_and_article4 :
    clauses.map (fun c => (c.prov, touch c.prov)) =
      [(⟨12, some 3, none⟩, .unlisted), (⟨14, some 1, none⟩, .unlisted), (⟨18, some 3, none⟩, .nonDerogable),
       (⟨19, some 3, none⟩, .unlisted), (⟨21, none, none⟩, .unlisted), (⟨22, some 2, none⟩, .unlisted)] := by decide

end ICCPR.M2
