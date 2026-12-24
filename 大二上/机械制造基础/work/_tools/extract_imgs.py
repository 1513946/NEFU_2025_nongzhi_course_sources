import sys, os, zipfile
from docx import Document
from docx.oxml.ns import qn

def extract(path, outdir):
    os.makedirs(outdir, exist_ok=True)
    doc = Document(path)
    bib = doc.part.package.image_parts
    # map rId -> image in order of appearance
    n = 0
    for rel_id, rel in doc.part.rels.items():
        if "image" in rel.reltype:
            n += 1
            ext = rel.target_part.partname.ext
            out = os.path.join(outdir, f"img{n}.{ext}")
            with open(out, "wb") as f:
                f.write(rel.target_part.blob)
            print(out, rel.target_part.partname)

if __name__ == "__main__":
    extract(sys.argv[1], sys.argv[2])
