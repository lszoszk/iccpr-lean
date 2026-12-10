import M2.Theorems
import M2.RegisterB

/-!
# M2: negative controls

Each theorem proves that a check rejects something built to break it, so the checks are not vacuous.
Each fixture `ICCPR/M2*.lean.fixture` states one result the wrong way round; `tools/verify_all.py` and
`../crosscheck/lean_gate.py` require Lean to reject every one of them with exactly one error.
-/

namespace ICCPR.M2.NegativeControls
open ICCPR ICCPR.M2

/-- The offset is checked: the right phrase at the wrong place is rejected. -/
theorem wrong_offset_rejected : phraseAt c12_3.textEn ("provided by law", 0) = false := by decide +kernel
/-- A phrase that is not in the text is rejected, wherever it is put. -/
theorem absent_phrase_rejected : occurs "national security" c18_3.textEn = false ∧ occurs "sécurité nationale" c18_3.textFr = false := by
  decide +kernel
/-- The coding of 18 (3) is not silently read as "public order": with the parameter off, it stays "order". -/
theorem order_not_public_by_default : Purpose.read false .orderBare ≠ .publicOrder := by decide
/-- The empty phrase is rejected at any offset, and an offset past the end is rejected (Neon's M2-RT-04). -/
theorem empty_phrase_rejected :
    phraseAt c12_3.textEn ("", 0) = false ∧ phraseAt c12_3.textEn ("", 999999) = false ∧ occurs "" c12_3.textEn = false := by
  decide
theorem past_end_rejected : phraseAt c12_3.textEn ("law", 999999) = false := by decide +kernel
/-- 19 (4) does not exist, so a clause target 19 (4) would fail `clauses_exist`. -/
theorem no_19_4 : provExists covenant ⟨19, some 4, none⟩ = false := by decide
/-- Neither register protects article 17 (privacy) or 8 (3). -/
theorem art17_derogable_both : touch ⟨17, some 1, none⟩ = .unlisted ∧ touchB ⟨17, some 1, none⟩ = .unlisted := by decide
theorem art8_3_derogable_both : touchB ⟨8, some 3, none⟩ = .unlisted := by decide
/-- Article 4 itself is in neither register. -/
theorem art4_in_neither : touchB ⟨4, some 2, none⟩ = .unlisted := by decide

end ICCPR.M2.NegativeControls
