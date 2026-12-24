# -*- coding: utf-8 -*-
"""Fill student info into the homework doc, rebuild DOCX + PDF and rename the
copies according to the course README (学号、姓名、班级).

Usage:
    python fill_info.py <学号> <姓名> <班级> [专业]

Example:
    python fill_info.py 2023021234 张三 机械2301
"""
import json, os, shutil, subprocess, sys

PY = sys.executable
NODE = r"D:\Application\DeepSeek_Harness\resources\runtime\primary-runtime\dependencies\node\bin\node.exe"
CLI = r"D:\Application\DeepSeek_Harness\resources\app.asar.unpacked\dsh\node_modules\@deepseek-ai\libreoffice-kit\lib\cli.js"

BUILD = r"work\_tools\build_docx.py"
SPECS = [r"work\_tools\spec.json", r"work\_tools\spec_all.json",
         r"work\_tools\spec_review.json"]


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        return 1
    sid, name, klass = sys.argv[1], sys.argv[2], sys.argv[3]
    major = sys.argv[4] if len(sys.argv) > 4 else ""

    for sp in SPECS:
        with open(sp, encoding="utf-8") as f:
            spec = json.load(f)
        spec["meta"]["学号"] = sid
        spec["meta"]["姓名"] = name
        spec["meta"]["班级"] = klass
        if major:
            spec["meta"]["专业"] = major
        with open(sp, "w", encoding="utf-8") as f:
            json.dump(spec, f, ensure_ascii=False, indent=1)
        print("updated", sp)

    docx = r"work\机械制造基础作业_第1-3章.docx"
    pdf = r"work\机械制造基础作业_第1-3章.pdf"
    subprocess.run([PY, BUILD, r"work\_tools\spec_all.json", docx], check=True)
    if os.path.exists(pdf):
        os.remove(pdf)
    subprocess.run([NODE, CLI, "convert", "--input", docx, "--output", pdf], check=True)

    base = f"{sid} {name} {klass}"
    out_docx = os.path.join(r"work", base + ".docx")
    out_pdf = os.path.join(r"work", base + ".pdf")
    shutil.copyfile(docx, out_docx)
    shutil.copyfile(pdf, out_pdf)
    print("renamed copies:")
    print(" ", out_docx)
    print(" ", out_pdf)
    return 0


if __name__ == "__main__":
    sys.exit(main())
