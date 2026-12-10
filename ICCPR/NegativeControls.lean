import ICCPR.RegisterTypes

/-!
# Negative controls

Each theorem proves that a check rejects a record built to break it, so the checks are not vacuous.
The `*.lean.fixture` files state checks the wrong way round (mutations); `tools/verify_all.py` and the gate require
Lean to reject each with exactly one error, the one named in its `-- EXPECT_ERROR:` line.
-/

namespace ICCPR.NegativeControls
open ICCPR

theorem no_article_54 : provExists covenant ⟨54, none, none⟩ = false := by decide
theorem no_article_8_para_4 : provExists covenant ⟨8, some 4, none⟩ = false := by decide
/-- Article 41 (1) ends at (h); "(i)" is an item of (h), not a sub-paragraph (layout fix in `extract_text.py`). -/
theorem no_41_1_i : provExists covenant ⟨41, some 1, some 'i'⟩ = false := by decide
/-- "Article 615 of the CPC" was once read as article 61; the register check rejects such a notice. -/
theorem no_article_61_from_cpc :
    noticeOk { key := 0, source := .cn, state := 1, date := 20240301, provs := [⟨61, none, none⟩] } = false := by decide
theorem feb_29_2023_invalid : validDate 20230229 = false ∧ validDate 20240229 = true := by decide
theorem before_entry_into_force_rejected :
    noticeOk { key := 0, source := .untc, state := 1, date := 19751231, provs := [] } = false := by decide
theorem article_8_3_is_derogable : touch ⟨8, some 3, none⟩ = .unlisted := by decide
theorem article_4_not_listed : touch ⟨4, some 2, none⟩ = .unlisted := by decide
/-- A notice must carry a State of the UNTC list (0 = no match). -/
theorem state_zero_rejected :
    noticeOk { key := 0, source := .cn, state := 0, date := 20240301, provs := [] } = false := by decide
/-- Year 0 is not a date. -/
theorem year_zero_invalid : validDate 101 = false := by decide
/-- A date after the snapshot is rejected. -/
theorem after_snapshot_rejected :
    noticeOk { key := 0, source := .untc, state := 1, date := 20261231, provs := [] } = false := by decide

end ICCPR.NegativeControls
