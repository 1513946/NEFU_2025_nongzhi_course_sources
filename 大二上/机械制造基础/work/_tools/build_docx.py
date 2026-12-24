# -*- coding: utf-8 -*-
"""Build the homework DOCX from a JSON content spec."""
import json, sys, os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SONG = "宋体"
HEI = "黑体"
KAI = "楷体"
TIMES = "Times New Roman"

# When True: answers are rendered in one uniform face (宋体, no bold at all),
# inline ** emphasis is stripped instead of bolded.
PLAIN = False


def set_run_font(run, cn=SONG, size=12, bold=False, latin=TIMES):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = latin
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), cn)
    rFonts.set(qn("w:ascii"), latin)
    rFonts.set(qn("w:hAnsi"), latin)


def add_para(doc, text, cn=SONG, size=12, bold=False, indent=True,
             align=None, space_before=0, space_after=3, line=18, first_line=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = Pt(line)
    if first_line is not None:
        pf.first_line_indent = Cm(first_line)
    elif indent:
        pf.first_line_indent = Pt(size * 2)  # two Chinese chars
    if align is not None:
        p.alignment = align
    # support **bold** segments
    parts = text.split("**")
    for i, seg in enumerate(parts):
        if not seg:
            continue
        r = p.add_run(seg)
        emph = bold or ((i % 2 == 1) and not PLAIN)
        set_run_font(r, cn=cn, size=size, bold=emph)
    return p


def add_heading1(doc, text, page_break=False):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    if page_break:
        pf.page_break_before = True
    pf.space_before = Pt(6)
    pf.space_after = Pt(10)
    r = p.add_run(text)
    set_run_font(r, cn=HEI, size=16, bold=True)
    return p


def add_heading2(doc, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(10)
    pf.space_after = Pt(4)
    pf.keep_with_next = True
    parts = text.split("**")
    for i, seg in enumerate(parts):
        if not seg:
            continue
        r = p.add_run(seg)
        set_run_font(r, cn=(SONG if PLAIN else HEI), size=12, bold=True)
    return p


def add_table(doc, rows, width_cm=14.0, font_size=10.5, cw=None):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    if cw:
        tblPr = t._tbl.tblPr
        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        tblPr.insert_element_before(layout, "w:tblCellMar", "w:tblLook",
                                    "w:tblCaption", "w:tblDescription")
        grid = t._tbl.find(qn("w:tblGrid"))
        if grid is not None:
            for gc, w in zip(grid.findall(qn("w:gridCol")), cw):
                gc.set(qn("w:w"), str(int(round(w * 567))))
    for i, row in enumerate(rows):
        # keep the table on one page
        trPr = t.rows[i]._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        for j, val in enumerate(row):
            cell = t.cell(i, j)
            if cw and j < len(cw):
                cell.width = Cm(cw[j])
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            if i < len(rows) - 1:
                p.paragraph_format.keep_with_next = True
            parts = str(val).split("**")
            for k, seg in enumerate(parts):
                if not seg:
                    continue
                r = p.add_run(seg)
                set_run_font(r, cn=SONG, size=font_size,
                             bold=False if PLAIN else (i == 0 or k % 2 == 1))
    return t


def add_field(par, instr, size=9, text="1"):
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), instr)
    r = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(size * 2)))
    rPr.append(sz)
    r.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    r.append(t)
    fld.append(r)
    par._p.append(fld)


def add_footer_page_numbers(doc, size=9):
    sec = doc.sections[0]
    footer = sec.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    def run(txt):
        r = p.add_run(txt)
        set_run_font(r, cn=SONG, size=size)
    run("第 ")
    add_field(p, " PAGE ", size=size)
    run(" 页 / 共 ")
    add_field(p, " NUMPAGES ", size=size)
    run(" 页")


def build(spec, out_path):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.6)
    sec.right_margin = Cm(2.6)
    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.5)

    style = doc.styles["Normal"]
    style.font.name = TIMES
    style.font.size = Pt(12)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), SONG)

    meta = spec.get("meta", {})
    global PLAIN
    PLAIN = bool(meta.get("plain"))
    # ---------- title block ----------
    add_para(doc, meta.get("course", "机械制造基础"), cn=HEI, size=22, bold=True,
             indent=False, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=0,
             space_after=6, line=34)
    add_para(doc, meta.get("subtitle", "课程作业（第1—3章）"), cn=HEI, size=15,
             bold=True, indent=False, align=WD_ALIGN_PARAGRAPH.CENTER,
             space_after=14, line=26)

    info = [("姓　　名", meta.get("姓名", "")), ("学　　号", meta.get("学号", "")),
            ("专业班级", meta.get("班级", "")), ("专　　业", meta.get("专业", ""))]
    info = [f for f in info if f[1] or f[0] != "专　　业"]

    def field(label, value, width=10):
        return label + "：" + (value if value else "＿" * width)

    lines = []
    for k in range(0, len(info), 2):
        chunk = info[k:k + 2]
        lines.append("　　" + "　　".join(field(*f) for f in chunk))
    for ln in lines:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = Pt(22)
        r = p.add_run(ln)
        set_run_font(r, cn=SONG, size=12)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    # horizontal rule under info
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "000000")
    pbdr.append(bottom)
    pPr.append(pbdr)

    for ci, ch in enumerate(spec["chapters"]):
        add_heading1(doc, ch["title"], page_break=(ci > 0))
        for q in ch["questions"]:
            add_heading2(doc, q["q"])
            for block in q["blocks"]:
                t = block.get("t", "p")
                if t == "p":
                    add_para(doc, block["v"], indent=block.get("indent", True))
                elif t == "li":
                    add_para(doc, block["v"], indent=False, first_line=0.74)
                elif t == "img":
                    pp = doc.add_paragraph()
                    pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    pp.paragraph_format.space_before = Pt(4)
                    pp.paragraph_format.space_after = Pt(4)
                    run = pp.add_run()
                    run.add_picture(block["v"], width=Cm(block.get("w", 13.5)))
                    # explicitly remove any picture outline (LibreOffice otherwise
                    # draws a hairline frame around inline images)
                    pic_sp = run._r.find(".//" + qn("pic:spPr"))
                    if pic_sp is not None:
                        ln = OxmlElement("a:ln")
                        ln.append(OxmlElement("a:noFill"))
                        pic_sp.append(ln)
                    if block.get("cap"):
                        cp = doc.add_paragraph()
                        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        cp.paragraph_format.space_after = Pt(6)
                        r = cp.add_run(block["cap"])
                        set_run_font(r, cn=KAI, size=10.5)
                elif t == "table":
                    add_table(doc, block["v"], font_size=block.get("fs", 10.5),
                              cw=block.get("cw"))
                    sp = doc.add_paragraph()
                    sp.paragraph_format.space_after = Pt(2)
                elif t == "kv":
                    add_para(doc, block["v"], indent=False, first_line=0.74)
            add_para(doc, "", indent=False, space_after=2)

    add_footer_page_numbers(doc)
    doc.save(out_path)
    print("saved", out_path)


if __name__ == "__main__":
    spec_path = sys.argv[1]
    out = sys.argv[2]
    with open(spec_path, encoding="utf-8") as f:
        spec = json.load(f)
    build(spec, out)
