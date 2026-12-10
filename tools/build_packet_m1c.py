#!/usr/bin/env python3
"""Build ../packet_m1c/ for Neon's Phase 3 on the merged state (M1c, 10 December 2026).

PRIMARY_SOURCES:
- the M2 packet's sources (English A/RES text, French CTC paragraphs and page images, GC 29, notices), copied;
- iccpr_en_ctc.txt: the English text as now encoded (A/RES text plus the 13 replacements in data/articles.json), in the
  same rendering as iccpr_en.txt, so the two files differ in exactly those places;
- ctc_en/: the CTC page images of the 13 variants; ctc_zh/p072.png: Chinese article 25;
- structure/: the blind structure readings of the FR, RU, ES and ZH texts.
"""
import hashlib, json, pathlib, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
PKT = PROJECT / "packet_m1c"
sys.path.insert(0, str(ROOT / "tools"))
import extract_text as et  # noqa: E402


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    if PKT.exists():
        shutil.rmtree(PKT)
    src = PKT / "PRIMARY_SOURCES"
    shutil.copytree(PROJECT / "packet_m2" / "PRIMARY_SOURCES", src)
    (PKT / "out").mkdir()
    shutil.copy(PROJECT / "packet_m2" / "SCHEMA_AND_RULES.md", PKT / "SCHEMA_AND_RULES.md")
    doc = json.loads(et.SOURCE.read_bytes())
    arts = doc["instruments"]["ICCPR"]
    lines = ["International Covenant on Civil and Political Rights (English), wording of the certified true copy",
             "Source: the A/RES/2200(XXI) text of iccpr_en.txt with the 13 replacements found on the CTC page images "
             "(../l0_ctc/L0_REPORT.md); pages in ctc_en/.",
             "Rendering: each article's stored text, preceded by a line 'Article N'. Headings of Parts are not included.", ""]
    for n in range(1, 54):
        lines.append(f"Article {n}")
        lines.extend(et.apply_ctc_variants(n, arts[str(n)]).split("\n"))
        lines.append("")
    (src / "iccpr_en_ctc.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (src / "ctc_en").mkdir()
    for p in sorted({v[5] for v in et.CTC_VARIANTS}):
        shutil.copy(PROJECT / "l0_ctc" / "pages" / f"p{p:03d}.png", src / "ctc_en" / f"p{p:03d}.png")
    (src / "ctc_zh").mkdir()
    shutil.copy(PROJECT / "l0_ctc" / "pages_ml" / "zh" / "p072.png", src / "ctc_zh" / "p072.png")
    (src / "structure").mkdir()
    for f in sorted((PROJECT / "l0_ctc" / "readings").glob("ml_*_[AB].jsonl")):
        shutil.copy(f, src / "structure" / f.name)
    files = sorted(p for p in src.rglob("*") if p.is_file())
    (PKT / "PACKET_MANIFEST.json").write_text(json.dumps({
        "milestone": "M1c (Phase 3, merged state)",
        "snapshot_ref": "sha256:" + sha(ROOT / "data_manifest.json"),
        "files": {str(p.relative_to(PKT)): sha(p) for p in files}}, ensure_ascii=False, indent=1) + "\n")
    print(len(files), "files in", PKT)


if __name__ == "__main__":
    main()
