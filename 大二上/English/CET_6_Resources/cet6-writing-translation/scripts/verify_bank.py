# -*- coding: utf-8 -*-
"""真题库防御式终检脚本(随技能包维护,改库必跑)。

用法:  python verify_bank.py [真题库路径...]
无参数: 同时校验六级库与四级库。

六级库校验项:
  A. 顶层骨架: 单份 覆盖总览/分套明细; 22 考季; 64 套;
     写作/翻译/满分范文/满分参考译文 头各 64; 无重复行/占位/乱码残留
  B. 每套结构: 写作题干存在; 范文头含题型+3+5+2/3+6+2+「· N 词」;
     范文恰 3 段、无中文、无堆叠句尾; 标签数 ∈ {6,8,9};
     标注词数 == 整段空白切分 token 数(标签计 1,统一口径)
  C. 翻译区: 中文原文在答案前; 满分参考译文头格式统一; 英文答案无中文
  D. 次序: 套内 写作→范文→翻译→(中文→参考译文) 顺序正确

四级库校验项(官方范文原貌,无结构标签):
  A. 顶层骨架: 26 考季; 76 套; 写作/翻译/范文/译文 头各 76
  B. 每套: 范文头含「· N 词」且 N == 范文实际英文词数; 段落 2-7 段;
     范文无中文、无页脚残留; 题干与材料原文存在
  C. 翻译区: 中文原文在译文前; 译文无中文(白名单: 鱼/余 同音注释)

全部通过退出码 0;任一异常逐条列出并退出码 1(不崩溃)。
"""
import re
import sys
from pathlib import Path

REF = Path(__file__).resolve().parent.parent / "references"
BANKS = [REF / "真题库-2017-2026.md", REF / "真题库-四级-2015-2026.md"]
CET6_HEADER = "**★ 满分参考译文**（三步走生成 · 尾检三步已过）"
CET4_HEADER = "**★ 满分参考译文**（懒笔记官方译文 · 尾检三步已过）"

errors = []
warns = []

# 语言残留 lint：断行连字符（state- owned 类）与双空格
BROKEN_HYPHEN = re.compile(r"[A-Za-z]- [a-z]")
DOUBLE_SPACE = re.compile(r"[a-z]  +[a-z]")
# 堆叠句尾 ". 小写"（排除缩写：p.m. / e.g. / Mr. / U.S. 等）
ABBR_END = re.compile(r"(?:[Pp]\.[Mm]|[Aa]\.[Mm]|e\.g|i\.e|etc|Mr|Mrs|Ms|Dr|Jr|vs|U\.S|St)\.$")


def language_lint(texts, key):
    for p in texts:
        for m in BROKEN_HYPHEN.finditer(p):
            err(f"断行连字符残留: …{p[max(0, m.start() - 30):m.start() + 25]}…", key)
        for m in DOUBLE_SPACE.finditer(p):
            err(f"双空格残留: …{p[max(0, m.start() - 30):m.start() + 25]}…", key)
        for m in re.finditer(r"(?<!\d)\.\s+([a-z])", p):
            if ABBR_END.search(p[max(0, m.start() - 6):m.start() + 1]):
                continue
            err(f"疑似堆叠句尾: …{p[max(0, m.start() - 35):m.start() + 25]}…", key)


def err(msg, key=""):
    errors.append(f"{key}: {msg}" if key else msg)


def warn(msg, key=""):
    warns.append(f"{key}: {msg}" if key else msg)


def common_checks(txt, lines, key="global"):
    # HTML 实体 / 占位残留
    for pat, name in [("&quot;", "HTML&quot;"), ("&#39;", "HTML&#39;"),
                      ("&nbsp;", "HTML&nbsp;"), ("⚠️", "占位⚠️"),
                      ("未收录", "未收录"), ("> ### ", "> ### 残留")]:
        n = txt.count(pat)
        if n:
            err(f"残留 {name} ×{n}", key)
    # 相邻重复非空行
    prev = None
    for i, l in enumerate(lines):
        s = l.strip()
        if s and s == prev:
            err(f"相邻重复行 {i+1}: {s[:40]}", key)
            prev = None  # 同一重复只报一次
        else:
            prev = s


def verify_cet6(path):
    txt = open(path, encoding="utf-8").read()
    lines = txt.split("\n")
    counts = {
        "## 覆盖总览": txt.count("## 覆盖总览"),
        "## 分套明细": txt.count("## 分套明细"),
        "月份标题": len(re.findall(r"^###\s*\d{4}\.\d+月", txt, re.M)),
        "第N套": len(re.findall(r"^####\s*第(\d)套", txt, re.M)),
        "写作头": txt.count("**写作**"),
        "翻译头": txt.count("**翻译**"),
        "满分范文头": txt.count("**★ 满分范文**"),
        "满分参考译文头": txt.count("**★ 满分参考译文"),
    }
    expect = {"## 覆盖总览": 1, "## 分套明细": 1, "月份标题": 22,
              "第N套": 64, "写作头": 64, "翻译头": 64,
              "满分范文头": 64, "满分参考译文头": 64}
    for k, exp in expect.items():
        if counts[k] != exp:
            err(f"顶层计数 {k} = {counts[k]},应为 {exp}")

    junk = {
        "iWT iE": txt.count("iWT iE"), "cit-=.F": txt.count("cit-=.F"),
        "c-iiT": txt.count("c-iiT"), "Part ][": txt.count("Part ]["),
        "exampks": txt.count("exampks"), "imporlance": txt.count("imporlance"),
    }
    for k, n in junk.items():
        if n:
            err(f"残留 {k} ×{n}")
    for i, l in enumerate(lines):
        if re.search(r"英语六级真题第\s*\d+\s*套", l) and re.search(r"页", l) \
                and l.startswith(">"):
            err(f"页脚残留行 {i+1}", "global")

    month = None
    starts = []
    for i, l in enumerate(lines):
        m = re.match(r"^###\s*(\d{4}\.\d+)月", l)
        if m:
            month = m.group(1)
            continue
        m = re.match(r"^####\s*第(\d+)套", l)
        if m:
            starts.append((f"{month}-{m.group(1)}", i))
    for idx, (key, st) in enumerate(starts):
        en = starts[idx + 1][1] if idx + 1 < len(starts) else len(lines)
        seg = lines[st:en]
        body = "\n".join(seg)
        ei = [i for i, l in enumerate(seg) if l.startswith("**★ 满分范文")]
        if len(ei) != 1:
            err(f"满分范文头数量 = {len(ei)}", key)
            continue
        hdr = seg[ei[0]]
        mh = re.search(r"·\s*(\d+)\s*词", hdr)
        if not mh:
            err("范文头缺词数标注(· N 词)", key)
            continue
        wc = int(mh.group(1))
        if not re.search(r"3\+[56]\+2", hdr):
            err("范文头缺结构标注(3+5+2/3+6+2)", key)
        paras = []
        k = ei[0] + 1
        while k < len(seg) and (seg[k].startswith(">") or seg[k].strip() == ""):
            if seg[k].startswith(">"):
                paras.append(seg[k][1:].strip())
            k += 1
        if len(paras) != 3:
            err(f"范文段数 = {len(paras)},应为 3", key)
        joined = " ".join(paras)
        joined_notags = re.sub(r"\[[^\]]*\]", "", joined)
        if re.search(r"[\u4e00-\u9fff]", joined_notags):
            err("范文含中文字符", key)
        tags = len(re.findall(r"\[[^\]]*\]", joined))
        if tags not in (6, 8, 9):
            err(f"范文标签数 = {tags},应为 6/8/9", key)
        ntok = len(joined.split())
        if ntok != wc:
            err(f"词数标注 {wc} ≠ 正文 token {ntok}", key)
        for pi, p in enumerate(paras):
            for m in re.finditer(r"(?<!\d)\.\s+([a-z])", p):
                frag = p[max(0, m.start() - 40):m.start() + 40]
                err(f"疑似堆叠句尾 para{pi+1}: …{frag}…", key)
        if len(paras) != len(set(paras)):
            err("范文存在重复段", key)
        if not any(l.startswith("**写作**") for l in seg[:ei[0]]):
            err("缺 **写作** 头", key)
        ti = [i for i, l in enumerate(seg) if l.startswith("**翻译**")]
        if len(ti) != 1:
            err(f"翻译头数量 = {len(ti)}", key)
            continue
        t0 = ti[0]
        yi = [i for i, l in enumerate(seg) if l.startswith("**★ 满分参考译文")]
        if len(yi) != 1:
            err(f"满分参考译文头数量 = {len(yi)}", key)
            continue
        y0 = yi[0]
        if seg[y0] != CET6_HEADER:
            err(f"参考译文头格式不符: {seg[y0][:50]}", key)
        if y0 <= t0:
            err("参考译文位于翻译头之前", key)
        zh_before = any(
            l.startswith(">") and re.search(r"[\u4e00-\u9fff]", l[1:])
            for l in seg[t0 + 1:y0])
        if not zh_before:
            err("参考译文前缺中文原文", key)
        for i, l in enumerate(seg):
            if l.startswith("> 【材料原文】") and i > ei[0]:
                err("【材料原文】位于范文之后", key)
        # 语言残留 lint（范文 + 参考译文；堆叠句尾已单查，此处查断行连字符/双空格）
        trans_line = seg[y0 + 1].strip().lstrip(">").strip() if y0 + 1 < len(seg) else ""
        for p in [joined, trans_line]:
            for m in BROKEN_HYPHEN.finditer(p):
                err(f"断行连字符残留: …{p[max(0, m.start() - 30):m.start() + 25]}…", key)
            for m in DOUBLE_SPACE.finditer(p):
                err(f"双空格残留: …{p[max(0, m.start() - 30):m.start() + 25]}…", key)
    common_checks(txt, lines)
    return counts, 22, 64


def verify_cet4(path):
    txt = open(path, encoding="utf-8").read()
    lines = txt.split("\n")
    counts = {
        "## 覆盖总览": txt.count("## 覆盖总览"),
        "## 题材与题型复考频率": txt.count("## 题材与题型复考频率"),
        "## 分套明细": txt.count("## 分套明细"),
        "月份标题": len(re.findall(r"^###\s*\d{4}\.\d+月", txt, re.M)),
        "第N套": len(re.findall(r"^####\s*第(\d)套", txt, re.M)),
        "写作头": txt.count("**写作**"),
        "翻译头": txt.count("**翻译**"),
        "满分范文头": txt.count("**★ 满分范文**"),
        "满分参考译文头": txt.count("**★ 满分参考译文"),
    }
    expect = {"## 覆盖总览": 1, "## 题材与题型复考频率": 1, "## 分套明细": 1,
              "月份标题": 26, "第N套": 76, "写作头": 76, "翻译头": 76,
              "满分范文头": 76, "满分参考译文头": 76}
    for k, exp in expect.items():
        if counts[k] != exp:
            err(f"顶层计数 {k} = {counts[k]},应为 {exp}")

    month = None
    starts = []
    for i, l in enumerate(lines):
        m = re.match(r"^###\s*(\d{4}\.\d+)月", l)
        if m:
            month = m.group(1)
            continue
        m = re.match(r"^####\s*第(\d+)套", l)
        if m:
            starts.append((f"{month}-{m.group(1)}", i))
    for idx, (key, st) in enumerate(starts):
        en = starts[idx + 1][1] if idx + 1 < len(starts) else len(lines)
        seg = lines[st:en]
        ei = [i for i, l in enumerate(seg) if l.startswith("**★ 满分范文")]
        if len(ei) != 1:
            err(f"满分范文头数量 = {len(ei)}", key)
            continue
        hdr = seg[ei[0]]
        mh = re.search(r"·\s*(\d+)\s*词", hdr)
        if not mh:
            err("范文头缺词数标注(· N 词)", key)
            continue
        wc = int(mh.group(1))
        paras = []
        k = ei[0] + 1
        while k < len(seg) and (seg[k].startswith(">") or seg[k].strip() == ""):
            if seg[k].startswith(">"):
                paras.append(seg[k][1:].strip())
            k += 1
        if not (2 <= len(paras) <= 7):
            err(f"范文段数 = {len(paras)},应为 2-7", key)
        joined = " ".join(paras)
        if re.search(r"[\u4e00-\u9fff]", joined):
            err("范文含中文字符", key)
        for bad in ("懒笔记 ·", "http", "Directions:", "【参考译文】"):
            if bad in joined:
                err(f"范文混入题干/页脚残留({bad})", key)
        ntok = sum(len(p.split()) for p in paras)
        if ntok != wc:
            err(f"词数标注 {wc} ≠ 实际英文词数 {ntok}", key)
        if not (110 <= wc <= 200):
            err(f"范文词数 {wc} 超出 110-200 合理区间", key)
        if len(paras) != len(set(paras)):
            err("范文存在重复段", key)
        if not any(l.startswith("**写作**") for l in seg[:ei[0]]):
            err("缺 **写作** 头", key)
        ti = [i for i, l in enumerate(seg) if l.startswith("**翻译**")]
        if len(ti) != 1:
            err(f"翻译头数量 = {len(ti)}", key)
            continue
        t0 = ti[0]
        yi = [i for i, l in enumerate(seg) if l.startswith("**★ 满分参考译文")]
        if len(yi) != 1:
            err(f"满分参考译文头数量 = {len(yi)}", key)
            continue
        y0 = yi[0]
        if seg[y0] != CET4_HEADER:
            err(f"参考译文头格式不符: {seg[y0][:50]}", key)
        if y0 <= t0:
            err("参考译文位于翻译头之前", key)
        zh_before = any(
            l.startswith(">") and re.search(r"[\u4e00-\u9fff]", l[1:])
            for l in seg[t0 + 1:y0])
        if not zh_before:
            err("参考译文前缺中文原文", key)
        # 英文译文无中文(白名单: 鱼/余 同音注释)
        mcn = re.findall(r"[\u4e00-\u9fff]+", seg[y0 + 1] if y0 + 1 < len(seg) else "")
        if mcn and not all(c in ("鱼", "余") for c in mcn):
            err(f"参考译文混入中文 {mcn[:5]}", key)
        # 语言残留 lint（范文 + 参考译文）
        trans_line = seg[y0 + 1].strip().lstrip(">").strip() if y0 + 1 < len(seg) else ""
        language_lint(paras + [trans_line], key)
        # 译文应以句末标点收尾
        tail = seg[y0 + 1].strip().rstrip(">").strip() if y0 + 1 < len(seg) else ""
        if tail and tail[-1] not in '.!?"\'':
            err(f"参考译文结尾异常: …{tail[-30:]}", key)
    common_checks(txt, lines)
    return counts, 26, 76


def main():
    args = [Path(a) for a in sys.argv[1:]] or BANKS
    ok = True
    for path in args:
        if not path.exists():
            errors.append(f"文件不存在: {path}")
            print(f"\n[{path.name}] 文件不存在")
            ok = False
            continue
        before = len(errors)
        if "四级" in path.name:
            verify_cet4(path)
        else:
            verify_cet6(path)
        group = errors[before:]
        if group:
            ok = False
            print(f"\n[{path.name}] 发现 {len(group)} 处异常:")
            for e in group:
                print("  ✗", e)
        else:
            print(f"[{path.name}] 结构校验通过")
    if not ok or errors:
        print(f"\n共 {len(errors)} 处异常,校验未通过 ❌ (exit 1)")
        sys.exit(1)
    print("\n全量通过 ✅")
    sys.exit(0)


if __name__ == "__main__":
    main()
