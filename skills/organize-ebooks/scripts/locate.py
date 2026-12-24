"""只读查找课程资料的 Markdown，并列出建议保存位置。"""

import argparse
import json
import os
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote


BOOKS = Path(r"D:\2025东林\农智电子书")
ARCHIVE = Path(r"D:\2025东林\电子书_pdf_&_markdown")
SKIP = {"_中间文件", "_markdown_assets", "assets", ".git", "__pycache__"}
ORIGIN = re.compile(r"\[(?:原\s*(?:PDF|文件|文档|课件|PPTX?|DOCX?)|来源)\]\((.+?)\)(?=$|\s|[·，。])", re.I | re.M)


def index_markdown(archive):
    """每批只扫描一次文件名，不读原件以及其他资料的正文。"""
    index, warnings = {}, []
    for folder, dirs, files in os.walk(archive, onerror=lambda e: warnings.append(str(e))):
        dirs[:] = [d for d in dirs if d.casefold() not in SKIP]
        for filename in files:
            path = Path(folder) / filename
            if path.suffix.casefold() in {".md", ".markdown"}:
                index.setdefault(path.stem.casefold(), []).append(path)
    return index, warnings


def origin_in_header(path, books):
    # 旧版链接的 ../ 层数可能已失效，按“农智电子书”后的相对路径识别。
    with path.open("r", encoding="utf-8-sig", errors="replace") as stream:
        header = stream.read(4096)
    if not header.strip():
        raise ValueError("空白文件")
    match = ORIGIN.search(header)
    if match:
        link = unquote(match.group(1).strip("<>")).replace("\\", "/")
        marker = books.name + "/"
        if marker in link:
            return Path(link.split(marker, 1)[1])
    return None


def course_path(rel):
    if len(rel.parts) >= 3 and re.fullmatch(r"大[一二三四五][上下]?", rel.parts[0]):
        return Path(*rel.parts[:2])
    return Path(*rel.parent.parts[:1])


@lru_cache(maxsize=16)
def course_names(folder):
    """只统计文件名，防止不同资源包的同名题目或不同格式共用目标路径。"""
    names, stems = Counter(), Counter()
    for base, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for filename in files:
            p = Path(base) / filename
            if p.suffix.lower() in {".pdf", ".ppt", ".pptx", ".doc", ".docx", ".md", ".markdown", ".xls", ".xlsx"}:
                names[filename.casefold()] += 1
                stems[p.with_suffix("")] += 1
    return names, stems


def locate(source, index, books=BOOKS, archive=ARCHIVE):
    source = (books / source).resolve()
    rel = source.relative_to(books)
    if not rel.name or source.is_dir():
        raise ValueError("请给出具体文件名")
    course, stem = course_path(rel), rel.stem
    names, stems = course_names(books / course)
    same_stem = stems[source.with_suffix("")] > 1
    english_pdf = (course.name.casefold() == "english" and rel.suffix.lower() == ".pdf"
                   and names[rel.name.casefold()] <= 1 and not same_stem)
    parent = archive if english_pdf else archive / rel.parent
    kind = rel.suffix[1:].upper() or "资料"
    label = f"{stem}_{kind}"
    target = parent / (label if same_stem else stem) / (stem + ".md")
    if len(str(target)) > 240:
        target = parent / kind / (stem + ".md")
    paths = [target, archive / rel.parent / (stem + ".md"),
             archive / stem / (stem + ".md"),
             archive / "农智电子书_markdown" / (stem + "_markdown.md")]
    matches, review = [], []
    for key in [stem.casefold(), stem.casefold() + "_markdown"]:
        for path in index.get(key, []):
            try:
                origin = origin_in_header(path, books)
                if origin == rel:
                    matches.append(path)
                elif origin is not None:
                    if origin.name != rel.name or course_path(origin) != course:
                        continue
                    review.append({"path": path, "reason": "同课程的原件路径有变化，核对版本"})
                elif ((path == target or (not same_stem and path == paths[1]))
                      and path.parent.is_relative_to(archive / rel.parent)):
                    matches.append(path)
                else:
                    review.append({"path": path, "reason": "仅文件名匹配，核对课程和版本"})
            except (OSError, ValueError) as exc:
                review.append({"path": path, "reason": str(exc)})

    matches.sort(key=lambda p: (paths.index(p) if p in paths else len(paths), str(p)))
    # 只在唯一可靠匹配时给出首选项，不把同名、旧版或多个候选自动当作正文。
    existing = source.is_file()
    first = matches[0] if len(matches) == 1 else None
    if first and existing and first.stat().st_mtime < source.stat().st_mtime:
        review.append({"path": first, "reason": "原件修改时间较新，核对内容是否变化"})
        first = None
    if len(matches) > 1:
        review.extend({"path": p, "reason": "存在多个对应版本"} for p in matches)
    return {
        "source": source, "source_exists": existing, "markdown": first,
        "check_before_use": review,
        "new_markdown_if_needed": target,
        "intermediate_dir": archive / "_中间文件" / rel.parent / label,
        "course_dir": books / course,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", nargs="+", help="原件绝对路径或相对于农智电子书的路径")
    args = parser.parse_args()
    index, warnings = index_markdown(ARCHIVE)
    results = []
    for source in args.sources:
        try:
            results.append(locate(source, index))
        except (ValueError, OSError) as exc:
            results.append({"source": source, "error": str(exc)})
    print(json.dumps({"warnings": warnings, "files": results},
                     ensure_ascii=False, default=str, indent=2))
    return int(any("error" in r for r in results))


if __name__ == "__main__":
    raise SystemExit(main())
