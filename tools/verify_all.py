#!/usr/bin/env python3
"""
Verification gate for the ICCPR Lean 4 project (local; adapted from the citation-audit certificate).

Checks:
  1. Static source scan: zero `sorry`, `admit`, `axiom `, `native_decide`, `unsafe`, `implemented_by`.
  2. Axiom audit: runs `lake env lean ICCPR/CheckAxioms.lean` and confirms no `sorryAx`,
     no `Lean.ofReduceBool` / `Lean.trustCompiler`, and only standard Lean axioms (`propext`,
     `Classical.choice`, `Quot.sound` — or none).
  3. Mutation fixtures: compiles every `ICCPR/*.lean.fixture` and asserts that Lean rejects each with exactly one
     error, the one named in its `-- EXPECT_ERROR:` line (a fixture without that line fails).
  4. SHA-256 check of `data/*.json`, of every file in the manifest's `source_sha256` (M2 data, the CTC PDF, the
     structure readings) and of the sources (Covenant text, UNTC page, the C.N. PDFs) when present; files not on
     this machine are reported as PROVENANCE NOT CHECKED (the gate, step 5, fails on them).
  0. M2/Data.lean regenerates identically (M2 merged on 10 December 2026, M1c).
  5. The cross-check kit's gate, ../crosscheck/lean_gate.py, with --require-sources (skipped when --without-gate is
     given; a missing kit is otherwise a failure).
"""

import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tempfile

LEAN_ROOT = pathlib.Path(__file__).resolve().parent.parent
FORBIDDEN_PATTERNS = [
    (r"\bsorry\b", "sorry"),
    (r"\badmit\b", "admit"),
    (r"\bnative_decide\b", "native_decide"),
    (r"^\s*axiom\b", "custom axiom"),
    (r"\bunsafe\b", "unsafe"),
    (r"implemented_by", "implemented_by"),
]
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def strip_comments(src: str) -> str:
    """Remove `--` line comments and `/- ... -/` block comments, which nest in Lean 4 (Neon, M1-RT-11).
    String literals are kept as they are."""
    out, i, depth, n = [], 0, 0, len(src)
    while i < n:
        if depth == 0 and src[i] == '"':
            j = i + 1
            while j < n and src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            out.append(src[i:j + 1]); i = j + 1
        elif src.startswith("/-", i):
            depth += 1; i += 2
        elif depth and src.startswith("-/", i):
            depth -= 1; i += 2
        elif depth:
            i += 1
        elif src.startswith("--", i):
            j = src.find("\n", i)
            i = n if j < 0 else j
        else:
            out.append(src[i]); i += 1
    return "".join(out)


def check_static_scan() -> list[str]:
    errors = []
    lean_files = sorted(LEAN_ROOT.rglob("*.lean"))
    lean_files = [p for p in lean_files if ".lake" not in p.parts]
    print(f"[1/5] Static scan across {len(lean_files)} .lean files...")
    for p in lean_files:
        clean = strip_comments(p.read_text(encoding="utf-8"))
        for pat, label in FORBIDDEN_PATTERNS:
            if re.search(pat, clean, flags=re.M):
                errors.append(f"Forbidden token '{label}' in {p.relative_to(LEAN_ROOT)}")
    if not errors:
        print("  OK: 0 sorry, 0 admit, 0 native_decide, 0 custom axioms.")
    return errors


def check_axioms() -> list[str]:
    print("[2/5] Running `lake env lean ICCPR/CheckAxioms.lean`...")
    proc = subprocess.run(
        ["lake", "env", "lean", "ICCPR/CheckAxioms.lean"],
        cwd=LEAN_ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return [f"CheckAxioms.lean failed (exit {proc.returncode}):\n{proc.stdout}\n{proc.stderr}"]
    errors = []
    axiom_lines = [ln for ln in proc.stdout.splitlines() if "depends on axioms:" in ln or "does not depend on any axioms" in ln]
    print(f"  Inspected {len(axiom_lines)} theorem axiom reports.")
    for ln in axiom_lines:
        if "does not depend on any axioms" in ln:
            continue
        m = re.search(r"depends on axioms:\s*\[([^\]]*)\]", ln)
        if not m:
            errors.append(f"Unparseable axiom line: {ln}")
            continue
        used = {a.strip() for a in m.group(1).split(",") if a.strip()}
        bad = used - ALLOWED_AXIOMS
        if bad:
            errors.append(f"Disallowed axioms {sorted(bad)} in: {ln}")
    if not axiom_lines:
        errors.append("No `#print axioms` output detected!")
    elif not errors:
        zero_ax = sum(1 for ln in axiom_lines if "does not depend on any axioms" in ln)
        print(f"  OK: all {len(axiom_lines)} theorems clean ({zero_ax} with ZERO axioms, rest standard Lean only).")
    return errors


def check_negative_control_rejection() -> list[str]:
    fixtures = sorted((LEAN_ROOT / "ICCPR").glob("*.lean.fixture"))
    print(f"[3/5] Running {len(fixtures)} mutation fixtures (Lean MUST reject each false claim)...")
    if not fixtures:
        return ["No mutation fixtures in ICCPR/"]
    errors = []
    for fixture in fixtures:
        src = fixture.read_text(encoding="utf-8")
        expect = re.search(r"^--\s*EXPECT_ERROR:\s*(.+)$", src, re.M)
        if not expect:
            errors.append(f"{fixture.name}: no `-- EXPECT_ERROR:` line")
            continue
        with tempfile.NamedTemporaryFile(suffix=".lean", dir=LEAN_ROOT / "ICCPR", delete=False, mode="w", encoding="utf-8") as tmp:
            tmp.write(src)
            tmp_path = pathlib.Path(tmp.name)
        try:
            proc = subprocess.run(["lake", "env", "lean", str(tmp_path.relative_to(LEAN_ROOT))],
                                  cwd=LEAN_ROOT, capture_output=True, text=True)
        finally:
            tmp_path.unlink(missing_ok=True)
        out = proc.stdout + proc.stderr
        # It must fail for the right reason (not an import error, a typo or a timeout).
        if proc.returncode == 0:
            errors.append(f"CRITICAL: Lean accepted the deliberately false fixture {fixture.name}!")
        elif out.count(": error:") != 1 or expect.group(1).strip() not in out:
            errors.append(f"{fixture.name} failed for an unexpected reason:\n{out[:1500]}")
    if not errors:
        print(f"  OK: Lean rejected all {len(fixtures)} fixtures, each with the expected single error.")
    return errors


def check_manifest() -> list[str]:
    manifest_path = LEAN_ROOT / "data_manifest.json"
    print("[4/5] Checking SHA-256 provenance manifest...")
    if not manifest_path.exists():
        return ["Missing data_manifest.json"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors, checked, skipped = [], 0, 0
    for name, expected in manifest.get("data_sha256", {}).items():
        p = LEAN_ROOT / "data" / name
        actual = hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
        if actual != expected:
            errors.append(f"SHA-256 mismatch for data/{name}")
        checked += 1
    for key in ("covenant_text", "untc_page"):
        src = manifest["sources"][key]
        p = pathlib.Path(src["file"])
        if not p.exists():
            skipped += 1
            continue
        if hashlib.sha256(p.read_bytes()).hexdigest() != src["sha256"]:
            errors.append(f"SHA-256 mismatch for source {key}: {p}")
        checked += 1
    # Every file in source_sha256 (M2 data, the CTC PDF, the structure readings and their scoring code ...), so the
    # check does not depend on the gate (Neon's M1C-P3-03). Paths are relative to this folder or the one above it.
    for rel, expected in manifest.get("source_sha256", {}).items():
        p = LEAN_ROOT / rel
        if not p.exists():
            p = LEAN_ROOT.parent / rel
        if not p.exists():
            if rel.startswith(("data/", f"{LEAN_ROOT.name}/")):
                errors.append(f"Missing committed file: {rel}")
                continue
            print(f"  PROVENANCE NOT CHECKED: {rel} is not on this machine.")
            skipped += 1
            continue
        if hashlib.sha256(p.read_bytes()).hexdigest() != expected:
            errors.append(f"SHA-256 mismatch for {rel}")
        checked += 1
    # The C.N. PDFs: the hash of their sorted SHA-256 hashes (Neon, M1-RT-08).
    pdfs = manifest["sources"]["cn_pdfs"]
    cn_dir = pathlib.Path(pdfs["dir"])
    der = json.loads((LEAN_ROOT / "data" / "derogations.json").read_text(encoding="utf-8"))
    files = [cn_dir / c["file"] for c in der["cn_notices"]]
    if cn_dir.exists() and all(f.exists() for f in files):
        agg = hashlib.sha256("".join(sorted(hashlib.sha256(f.read_bytes()).hexdigest() for f in files)).encode()).hexdigest()
        if agg != pdfs["sha256_of_sorted_hashes"] or len(files) != pdfs["count"]:
            errors.append(f"SHA-256 mismatch for the {len(files)} C.N. PDFs in {cn_dir}")
        checked += len(files)
    else:
        print(f"  PROVENANCE NOT CHECKED: the C.N. PDFs ({cn_dir}) are not on this machine.")
        skipped += 1
    if not errors:
        note = f" ({skipped} source sets not on this machine, skipped)" if skipped else ""
        print(f"  OK: {checked} files match recorded SHA-256 checksums{note}.")
    return errors


def check_lean_gate() -> list[str]:
    """Run the cross-check kit's gate (../crosscheck/lean_gate.py) when it is next to this project."""
    gate = LEAN_ROOT.parent / "crosscheck" / "lean_gate.py"
    print("[5/5] Cross-check gate (../crosscheck/lean_gate.py)...")
    if "--without-gate" in sys.argv:
        print("  NOT RUN (--without-gate): skipped by flag.")
        return []
    if not gate.exists():
        return ["../crosscheck/lean_gate.py is not present (run with --without-gate to skip it knowingly)"]
    proc = subprocess.run(
        [sys.executable, str(gate), "--lean-root", str(LEAN_ROOT), "--check-axioms-file", "ICCPR/CheckAxioms.lean",
         "--fixtures-dir", str(LEAN_ROOT / "ICCPR"), "--manifest", "data_manifest.json", "--require-sources"],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        return [f"lean_gate.py failed:\n{proc.stdout[-3000:]}\n{proc.stderr[-2000:]}"]
    print("  OK: LEAN GATE PASSED (static scan, axiom coverage, fixtures, source hashes).")
    return []


def check_generated_m2() -> list[str]:
    """M2/Data.lean is exactly what tools/gen_m2.py makes from the data (generated in a temporary copy, M1c)."""
    import shutil
    print("[0/5] M2/Data.lean regenerates identically from data/m2/ and data/articles.json...")
    with tempfile.TemporaryDirectory() as tmp:
        t = pathlib.Path(tmp)
        shutil.copytree(LEAN_ROOT / "tools", t / "tools")
        shutil.copytree(LEAN_ROOT / "data", t / "data")
        (t / "M2").mkdir()
        r = subprocess.run([sys.executable, str(t / "tools" / "gen_m2.py")], capture_output=True, text=True)
        fresh = t / "M2" / "Data.lean"
        if r.returncode or not fresh.is_file() or fresh.read_text() != (LEAN_ROOT / "M2" / "Data.lean").read_text():
            return [f"M2/Data.lean is stale or gen_m2.py failed: {r.stderr[-300:]}"]
    print("  OK")
    return []


def main() -> int:
    all_errors = []
    all_errors.extend(check_generated_m2())
    all_errors.extend(check_static_scan())
    all_errors.extend(check_axioms())
    all_errors.extend(check_negative_control_rejection())
    all_errors.extend(check_manifest())
    all_errors.extend(check_lean_gate())
    if all_errors:
        print("\nVERIFICATION FAILED:")
        for e in all_errors:
            print("  -", e)
        return 1
    print("\nALL CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
