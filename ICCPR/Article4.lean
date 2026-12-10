import ICCPR.References

/-!
# Article 4 (2): the provisions from which no derogation may be made

The list is typed by hand from the printed text and proved equal to what the reference extractor reads in
article 4 (2), so a slip in either shows up as a failed proof. Only the text of article 4 (2) is modelled here
(register (a)). The Human Rights Committee's wider reading in General Comment No. 29 (register (b)) is in
`M2/RegisterB.lean`.
-/

namespace ICCPR

/-- Article 4 (2): "No derogation from articles 6, 7, 8 (paragraphs 1 and 2), 11, 15, 16 and 18 may be made
    under this provision." -/
def nonDerogable : List Prov :=
  [⟨6, none, none⟩, ⟨7, none, none⟩, ⟨8, some 1, none⟩, ⟨8, some 2, none⟩, ⟨11, none, none⟩,
   ⟨15, none, none⟩, ⟨16, none, none⟩, ⟨18, none, none⟩]

/-- The hand-typed list is exactly the targets the extractor reads in article 4 (2). -/
theorem nonDerogable_eq_text :
    (internalRefs.filter (fun r => r.1 == "4(2)")).map (·.2) = nonDerogable := by decide

theorem nonDerogable_exist : nonDerogable.all (provExists covenant) = true := by decide

/-- How a provision named in a notification relates to article 4 (2). -/
inductive Touch
  | nonDerogable  -- the provision is, or lies inside, a provision listed in article 4 (2)
  | partly        -- an article named without paragraph, of which only some paragraphs are listed (article 8)
  | unlisted      -- not listed in article 4 (2); includes articles that are not rights (4, 5, 28-53): see README (renamed from `derogable`, M2-RT-10)
  deriving Repr, DecidableEq

def touch (p : Prov) : Touch :=
  if nonDerogable.any (fun q => q.art == p.art && (q.para == none || (p.para != none && q.para == p.para))) then
    .nonDerogable
  else if p.para == none && nonDerogable.any (fun q => q.art == p.art) then .partly
  else .unlisted

theorem touch_examples :
    touch ⟨7, none, none⟩ = .nonDerogable ∧
    touch ⟨18, some 3, none⟩ = .nonDerogable ∧   -- inside article 18, although 18 (3) is a limitation clause
    touch ⟨8, some 2, none⟩ = .nonDerogable ∧
    touch ⟨8, none, none⟩ = .partly ∧            -- "article 8" alone: paragraph 3 is derogable
    touch ⟨8, some 3, none⟩ = .unlisted ∧
    touch ⟨9, some 3, none⟩ = .unlisted := by decide

/-- Of the 53 articles named as a whole: 6 are listed, 1 (article 8) partly, 46 not. -/
theorem articles_by_touch :
    ((List.range' 1 53).filter (fun n => touch ⟨n, none, none⟩ == .nonDerogable)) = [6, 7, 11, 15, 16, 18] ∧
    ((List.range' 1 53).filter (fun n => touch ⟨n, none, none⟩ == .partly)) = [8] ∧
    ((List.range' 1 53).filter (fun n => touch ⟨n, none, none⟩ == .unlisted)).length = 46 := by decide

end ICCPR
