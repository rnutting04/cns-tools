import sys
from pdfminer.pdfparser import PDFParser
from pdfminer.pdfdocument import PDFDocument
from pdfminer.pdftypes import resolve1
from pdfminer.psparser import PSLiteral
def s(x):
    x = resolve1(x)
    if isinstance(x, bytes): return x.decode("latin1")
    if isinstance(x, PSLiteral): return "/" + x.name
    return x
with open(sys.argv[1], "rb") as fh:
    doc = PDFDocument(PDFParser(fh))
    form = resolve1(doc.catalog.get("AcroForm"))
    if not form: print("no acroform"); sys.exit()
    def walk(fields, prefix=""):
        for f in resolve1(fields):
            f = resolve1(f)
            name = s(f.get("T")) or ""
            full = prefix + name
            if "Kids" in f and any("T" in resolve1(k) for k in resolve1(f["Kids"])):
                walk(f["Kids"], full + "."); continue
            ap = resolve1(resolve1(f.get("AP") or {}).get("N")) if f.get("AP") else None
            states = [k for k in ap.keys()] if isinstance(ap, dict) else ""
            rect = [round(float(resolve1(v))) for v in resolve1(f.get("Rect") or [0,0,0,0])]
            print(repr(full), s(f.get("FT")), rect, states, s(f.get("V")))
    walk(form["Fields"])
