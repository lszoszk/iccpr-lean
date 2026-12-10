import ICCPR.Article4

/-!
# Derogation register: types and checks

A notice is either an entry of the UNTC page (section "Notifications under Article 4 (3)", by State and date
of receipt) or a depositary notification (C.N.). `provs` are the Covenant provisions the notice names in a
Covenant context (article 4 itself left out). Naming a provision is not the same as derogating from it: a notice
may name an article to say it is not derogated from, or to quote it (see `WHAT_LEAN_PROVES.md`).
-/

namespace ICCPR

inductive Source
  | untc
  | cn
  deriving Repr, DecidableEq, Inhabited

structure Notice where
  key : Nat                    -- UNTC: position on the page (1 = U0001); C.N.: position in the C.N. list
  source : Source
  state : Nat                  -- index of the State in the UNTC list (0 = no match)
  date : Nat                   -- yyyymmdd; 0 = not stated in the C.N.
  provs : List Prov
  link : Option Nat := none    -- C.N.: key of the UNTC entry that cites this C.N.
  linkDate : Nat := 0          -- C.N.: date of that UNTC entry
  headerState : Nat := 0       -- C.N.: the State named in the C.N. header, as an index in the UNTC list
  dateFromText : Bool := false -- UNTC: the page gives no date of receipt; `date` is the first date in the text
  deriving Repr, Inhabited

/-- Days since a fixed origin, for differences between `yyyymmdd` dates. -/
def dayNum (d : Nat) : Nat :=
  let y := d / 10000
  let m := d / 100 % 100
  let dd := d % 100
  let y' := if m ≤ 2 then y - 1 else y
  let m' := if m ≤ 2 then m + 9 else m - 3
  365 * y' + y' / 4 - y' / 100 + y' / 400 + (153 * m' + 2) / 5 + dd

def dayDiff (a b : Nat) : Nat := if dayNum a ≤ dayNum b then dayNum b - dayNum a else dayNum a - dayNum b

/-- Every named provision exists in the Covenant, the State is one of the UNTC list, and the date is a real date
    within the Covenant's life (a C.N. may lack a date; a UNTC entry may not). -/
def noticeOk (n : Notice) : Bool :=
  1 ≤ n.state &&
  n.provs.all (provExists covenant) &&
  (if n.date == 0 then n.source == .cn
   else validDate n.date && entryIntoForce ≤ n.date && n.date ≤ snapshot)

/-- The notice names a provision listed in article 4 (2), or article 8 without paragraph. -/
def namesListed (n : Notice) : Bool := n.provs.any (fun p => touch p != .unlisted)

/-- Consecutive UNTC entries of the same State whose dates go backwards (page order ≠ date order). -/
def outOfOrder : List Notice → List (Nat × Nat)
  | a :: b :: rest =>
    (if a.state == b.state && b.date < a.date then [(a.key, b.key)] else []) ++ outOfOrder (b :: rest)
  | _ => []

end ICCPR
