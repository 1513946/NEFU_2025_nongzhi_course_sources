import sys, json
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.oxml.ns import qn

def iter_block_items(parent):
    from docx.document import Document as _Doc
    if isinstance(parent, _Doc):
        parent_elm = parent.element.body
    else:
        parent_elm = parent._tc
    for child in parent_elm.iterchildren():
        if child.tag == qn('w:p'):
            yield Paragraph(child, parent)
        elif child.tag == qn('w:tbl'):
            yield Table(child, parent)

def dump(path):
    doc = Document(path)
    print("="*80)
    print("FILE:", path)
    print("="*80)
    idx = 0
    for block in iter_block_items(doc):
        if isinstance(block, Paragraph):
            txt = block.text.strip()
            has_img = 'graphicData' in block._p.xml
            if txt or has_img:
                print(f"[P{idx}][{block.style.name}]" + (" [IMAGE]" if has_img else "") + " " + txt)
            idx += 1
        else:
            print(f"[TABLE {len(block.rows)}x{len(block.columns)}]")
            for r in block.rows:
                cells = []
                for c in r.cells:
                    cells.append(c.text.strip().replace("\n"," / "))
                print("  | " + " | ".join(cells))

for p in sys.argv[1:]:
    dump(p)
