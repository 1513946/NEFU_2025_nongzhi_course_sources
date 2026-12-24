import sys, os, io, glob
import pypdfium2 as pdfium

def extract_text(path, outtxt):
    doc = pdfium.PdfDocument(path)
    lines = []
    for i, page in enumerate(doc):
        tp = page.get_textpage()
        txt = tp.get_text_range()
        lines.append(f"\n===== PAGE {i+1}/{len(doc)} =====\n")
        lines.append(txt)
        tp.close()
        page.close()
    with open(outtxt, "w", encoding="utf-8") as f:
        f.write("".join(lines))
    print("wrote", outtxt, "pages:", len(doc))

def render(path, outdir, pages=None, scale=2.0):
    os.makedirs(outdir, exist_ok=True)
    doc = pdfium.PdfDocument(path)
    n = len(doc)
    if pages is None:
        pages = range(n)
    for i in pages:
        if i < 0 or i >= n: continue
        page = doc[i]
        bmp = page.render(scale=scale)
        img = bmp.to_pil()
        out = os.path.join(outdir, f"p{i+1:02d}.png")
        img.save(out)
        print("rendered", out, img.size)
        page.close()

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "text":
        for p in sys.argv[2:]:
            base = os.path.splitext(os.path.basename(p))[0]
            extract_text(p, os.path.join("work", "_tools", "pdftxt", base + ".txt"))
    elif mode == "render":
        path = sys.argv[2]; outdir = sys.argv[3]
        pages = None
        if len(sys.argv) > 4:
            pages = [int(x) for x in sys.argv[4].split(",")]
        render(path, outdir, pages)
