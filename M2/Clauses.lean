import ICCPR.Article4

/-!
# M2: limitation clauses as data

A limitation clause (12 (3), 14 (1), 18 (3), 19 (3), 21, 22 (2)) is recorded by its wording: the words that close
the list, require a basis in law, require necessity, name a democratic society, and name each purpose, in English
and in French. Each phrase carries its character offset in the paragraph text, so `Clause.verbatim` checks it is a
literal piece of the text. Nothing here says what a word means; where the reading of a word is open, it is a
parameter (`Purpose.read`).
-/

namespace ICCPR.M2
open ICCPR

/-- The purposes for which a clause allows restrictions. `orderBare` and `healthBare` are the words "order" and
    "health" in article 18 (3), which the English text does not qualify as "public": whether "public safety"
    extends to them is a choice of reading (see `Purpose.read`). The tag follows the English text. The French text
    is the mirror image ("la sécurité, de l'ordre et de la santé publique": only health is public), so the French
    phrase of the `healthBare` term is "la santé publique"; `art18_3_languages_differ` states this (RT-01). -/
inductive Purpose
  | nationalSecurity | publicSafety | publicOrder | publicHealth | morals | rightsOfOthers
  | reputationsOfOthers  -- 19 (3) (a), its own purpose (decision A5, 10.12.2026)
  | privateLives | interestsOfJustice
  | orderBare | healthBare
  deriving Repr, DecidableEq

/-- Reading parameter: `publicExtends = true` reads 18 (3) "public safety, order, health" as public safety,
    public order and public health; `false` keeps "order" and "health" unqualified. -/
def Purpose.read (publicExtends : Bool) : Purpose → Purpose
  | .orderBare => if publicExtends then .publicOrder else .orderBare
  | .healthBare => if publicExtends then .publicHealth else .healthBare
  | p => p

/-- A purpose as worded: English and French phrase, each with its offset in the paragraph text. -/
structure Term where
  purpose : Purpose
  en : String
  enAt : Nat
  fr : String
  frAt : Nat
  deriving Repr

/-- A phrase and its character offset in a text. -/
abbrev Phrase := String × Nat

structure Clause where
  prov : Prov
  textEn : String
  textFr : String
  /-- The provisions the clause limits; the string names the element when only part is limited. -/
  targets : List (Prov × Option String)
  closureEn : Option Phrase
  closureFr : Option Phrase
  legalityEn : Option Phrase
  legalityFr : Option Phrase
  necessityEn : Option Phrase
  necessityFr : Option Phrase
  democraticEn : Option Phrase
  democraticFr : Option Phrase
  purposes : List Term
  extrasEn : List Phrase
  extrasFr : List Phrase
  deriving Repr

/-- `p` stands at offset `off` in `t`. An empty phrase, or one running past the end, is rejected
    (Neon's M2-RT-04: otherwise `("", n)` would pass for any `n`). -/
def phraseAt (t : String) (ph : Phrase) : Bool :=
  !ph.1.isEmpty && ph.2 + ph.1.length ≤ t.length && (t.toList.drop ph.2).take ph.1.length == ph.1.toList

def optAt (t : String) : Option Phrase → Bool
  | none => true
  | some ph => phraseAt t ph

/-- Every phrase of the clause is a literal piece of its English or French text. -/
def Clause.verbatim (c : Clause) : Bool :=
  optAt c.textEn c.closureEn && optAt c.textFr c.closureFr &&
  optAt c.textEn c.legalityEn && optAt c.textFr c.legalityFr &&
  optAt c.textEn c.necessityEn && optAt c.textFr c.necessityFr &&
  optAt c.textEn c.democraticEn && optAt c.textFr c.democraticFr &&
  c.purposes.all (fun t => phraseAt c.textEn (t.en, t.enAt) && phraseAt c.textFr (t.fr, t.frAt)) &&
  c.extrasEn.all (phraseAt c.textEn) && c.extrasFr.all (phraseAt c.textFr)

/-! ## Small string helpers (computed by the kernel) -/

def isPrefixL : List Char → List Char → Bool
  | [], _ => true
  | _, [] => false
  | a :: as, b :: bs => a == b && isPrefixL as bs

def occursL (p : List Char) : List Char → Bool
  | [] => p.isEmpty
  | t@(_ :: ts) => isPrefixL p t || occursL p ts

/-- `p` occurs somewhere in `t`. Used only on short phrases. The empty phrase occurs nowhere. -/
def occurs (p t : String) : Bool := !p.isEmpty && occursL p.toList t.toList

end ICCPR.M2
