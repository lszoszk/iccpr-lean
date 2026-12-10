#!/usr/bin/env python3
"""Merge the two French readings and compare the agreed text with the scan's own OCR layer, token by token.
Writes data/m2/fr_text_check.json (agreed text per unit, pages, OCR differences left for the image check).
data/m2/fr_text.json is the text after that image check."""
import difflib, json, os, pathlib, re, subprocess, unicodedata

HERE = pathlib.Path(__file__).resolve().parent.parent
# The certified true copy (CTC) PDF; set CTC_PDF to use another copy (Neon's M2-RT-08 (2)).
CTC = os.environ.get("CTC_PDF", str(pathlib.Path(__file__).resolve().parents[2] / "sources/ctc/ICCPR_certified_true_copy_Ch_IV_04.pdf"))
TOK = re.compile(r"\w+|[^\w\s]")


def norm(s):
    s = unicodedata.normalize("NFC", s).replace("’", "'").replace("`", "'")
    return s


def load(name):
    out = {}
    for f in (f"fr_{name}.jsonl", f"fr_{name}_2202.jsonl"):
        for line in (HERE / "data" / "m2" / "fr_readings" / f).read_text().splitlines():
            j = json.loads(line)
            if j["text"]:
                out[j["unit"]] = j
    return out


def ocr(pages):
    txt = ""
    for p in pages:
        r = subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), "-layout", CTC, "-"], capture_output=True, text=True)
        if r.returncode:  # Neon's M1C-P3-05: stop with the reason instead of failing later on empty text
            raise SystemExit(f"pdftotext failed on {CTC} p. {p}: {r.stderr.strip()[:200]}")
        txt += r.stdout + "\n"
    txt = re.sub(r"(\w)-\n\s*(\w)", r"\1\2", txt)  # join hyphenated line ends
    return TOK.findall(norm(txt))


A, B = load("A"), load("B")
result = {}
for u in A:
    a, b = norm(A[u]["text"]), norm(B[u]["text"])
    ta = TOK.findall(a)
    o = ocr(A[u]["pages"])
    sm = difflib.SequenceMatcher(None, ta, o, autojunk=False)
    # align to the best window of the OCR
    blocks = [m for m in sm.get_matching_blocks() if m.size]
    j0, j1 = blocks[0].b, blocks[-1].b + blocks[-1].size
    ops = [(t, " ".join(ta[i1:i2]), " ".join(o[j0 + k1:j0 + k2]))
           for t, i1, i2, k1, k2 in difflib.SequenceMatcher(None, ta, o[j0:j1], autojunk=False).get_opcodes() if t != "equal"]
    result[u] = {"pages": A[u]["pages"], "text": a, "readers_agree": a == b,
                 "reader_B_if_different": None if a == b else b,
                 "ocr_tokens_equal": sum(t[2] - t[1] for t in difflib.SequenceMatcher(None, ta, o[j0:j1], autojunk=False).get_opcodes() if t[0] == "equal"),
                 "tokens": len(ta), "ocr_differences": ops}
    print(u, f"{result[u]['ocr_tokens_equal']}/{len(ta)}", "agree" if a == b else "READERS DIFFER", ops)
(HERE / "data" / "m2" / "fr_text_check.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n")
