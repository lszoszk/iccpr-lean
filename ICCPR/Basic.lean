/-!
# ICCPR: core types

A provision of the Covenant (article, paragraph, sub-paragraph letter), the shape of the text (articles,
paragraphs, letters), and the test whether a provision exists in that shape. Dates are natural numbers
`yyyymmdd`. Everything here is decidable and computed by the kernel (`decide` / `rfl`); no `native_decide`.
-/

namespace ICCPR

/-- A provision: article, optional paragraph, optional sub-paragraph letter.
    `⟨8, some 1, none⟩` is article 8, paragraph 1; `⟨41, some 1, some 'c'⟩` is article 41 (1) (c). -/
structure Prov where
  art : Nat
  para : Option Nat := none
  sub : Option Char := none
  deriving Repr, DecidableEq

/-- A paragraph: its number (`none` for an article without numbered paragraphs) and its sub-paragraph letters. -/
structure Paragraph where
  num : Option Nat
  subs : List Char
  deriving Repr, DecidableEq

structure Article where
  num : Nat
  part : Nat
  paras : List Paragraph
  deriving Repr, DecidableEq

/-- Does provision `p` exist in the text `cov`? An article-level provision exists if the article does; a paragraph
    if the article has a paragraph with that number; a letter if that paragraph (or the unnumbered paragraph)
    has that sub-paragraph. -/
def provExists (cov : List Article) (p : Prov) : Bool :=
  match cov.find? (fun a => a.num == p.art) with
  | none => false
  | some a =>
    match p.para, p.sub with
    | none, none => true
    | some n, s =>
      match a.paras.find? (fun q => q.num == some n) with
      | none => false
      | some q => match s with
        | none => true
        | some c => q.subs.contains c
    | none, some c => a.paras.any (fun q => q.num == none && q.subs.contains c)

/-! ## Dates as `yyyymmdd` -/

def isLeap (y : Nat) : Bool := (y % 4 == 0 && y % 100 != 0) || y % 400 == 0

def daysIn (y m : Nat) : Nat :=
  match m with
  | 2 => if isLeap y then 29 else 28
  | 4 | 6 | 9 | 11 => 30
  | _ => 31

def validDate (d : Nat) : Bool :=
  let y := d / 10000
  let m := d / 100 % 100
  let dd := d % 100
  1 ≤ y && 1 ≤ m && m ≤ 12 && 1 ≤ dd && dd ≤ daysIn y m

/-- The Covenant entered into force on 23 March 1976 (article 49 (1); UNTC). -/
def entryIntoForce : Nat := 19760323

/-- Snapshot of the UNTC page used here. -/
def snapshot : Nat := 20261006

end ICCPR
