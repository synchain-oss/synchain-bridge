# -*- coding: utf-8 -*-
# Copyright (c) 2026 Synchain
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""断言 web/fonts/ 下分发的 woff2 `name` 表合乎 OFL-1.1：保留字体名、改名是否改干净、署名是否随分发；
另守两款改名字体的垂直度量（判据 6），以及只裁字形的 Noto Sans SC 与上游一致（判据 7）。

§3 限制的是「呈现给用户的主字体名」——字体 `name` 表里的家族名 / 子族 / 唯一 ID / 全名 /
PostScript 名 / 排版家族与子族等(PRESENTED_IDS),不只是文件名与 CSS family。
`scripts/fetch_fonts.py` 的 verify_font() 在生成期已做同类复核;本脚本把它搬进门禁,
让「重新生成字体」与「审查分发物」两条路都被守住:woff2 是 brotli 压缩的,grep 二进制
不命中**不等于**名字已清除,只有解出 name 表逐条比对才算证据。判定谓词在这里独立写一份,
不借生成侧的函数:两边共用一个谓词,它坏了两边会一起看不见。判据 3 / 6 管哪些文件也在这里独立登记
(RENAMED),不从生成侧的 RENAME 推:从 RENAME 里删掉一项,判据不会跟着悄悄关掉,而是判红。

判据:
  1. 登记齐全:目录里的 woff2、本脚本的 RESERVED、fetch_fonts.OUTPUTS 三者一一对应;
     改名登记(fetch_fonts.RENAME)里的保留字体名与 RESERVED 一致;本脚本的 RENAMED 与 fetch_fonts.RENAME
     一一对应、分发族名与上游族名一致,且这些文件在 OUTPUTS 里是本地子集化(kind "local");
     本脚本的 UPSTREAM_LAYOUT 与 fetch_fonts.PLAIN_RFN(只裁字形、不改名的本地子集)同样一一对应。
  2. 有保留字体名(RFN)的字体:署名记录(ATTRIBUTION_IDS)以外的**每一条** name 记录都不含 RFN
     (大小写不敏感;覆盖 PRESENTED_IDS,也覆盖 fvar 命名实例名、STAT 引用的 ≥256 名字与其余记录)。
  3. 改了名的字体(本脚本 RENAMED 登记的 Bridge Sans / Bridge Mono):署名以外的每一条 name 记录都不提上游族名
     (只比字母和数字、忽略大小写,"DMMono-Medium"、"DM-Mono-Medium"、"DM_Mono" 都算提到 "DM Mono");
     nameID 1/2/4/6(非 RIBBI 另加 16/17)等于登记名,nameID 25 与命名实例的 PostScript 名用登记的前缀;
     nameID 0/13/14 存在且非空。
  4. 所有字体:fvar / STAT 引用的 nameID 都存在(改名没有把被引用的记录删掉)。
  5. 所有字体:nameID 0(版权行)与 THIRD-PARTY-NOTICES.md「分发文件 nameID 0」表里该文件那一格逐字相等。
     只认这张表,不在全文里找子串(版权行的前半截在别处引文里也可能出现):找不到表、表里少一行、
     多出未登记的文件、某一行不是「`web/fonts/<文件>` | `<版权行>`」格式,都判红。
  6. 改了名的字体(同样按 RENAMED):垂直度量等于上一代子集的值(LINE_METRICS)——hhea 与 OS/2 typo 的 ascender / descender /
     lineGap 都是 1025 / -275 / 0,OS/2 fsSelection 置 USE_TYPO_METRICS(version ≥ 4),usWinAscent / usWinDescent
     不小于 1025 / 275,MVAR 不带纵向度量的变化量。中文界面的行盒高度与基线与改前一致靠它;写在字体文件里而不是
     CSS 的 ascent-/descent-/line-gap-override,较早的 WebKit(macOS 的 WKWebView)才会照样生效。
  7. 只裁字形、不改名的字体(UPSTREAM_LAYOUT 登记的 Noto Sans SC):nameID 0/7/13/14 都在且非空,族名与 PostScript 名、
     hhea / OS/2 typo / win 垂直度量、可变轴范围都等于登记的上游值。THIRD-PARTY-NOTICES.md 写了「name 表、垂直度量、
     wght 轴不动」,靠它守住:绕开 fetch_fonts.py 手工子集化(常用工具默认丢掉 7 / 13 / 14)会在这里判红。

nameID 0(版权) / 7(商标) / 13(许可证声明) / 14(许可证网址)**不参与 2、3 的名字断言**:OFL 惯例的版权行
本身就写着 "with Reserved Font Name ...",商标声明写着 "Source is a trademark of Adobe",那是 §2 要求
逐字保留的署名,不是违规残留。

依赖:
    fontTools + brotli(woff2 解压必需):`pip install fonttools brotli`

用法:
    python scripts/check-font-names.py [字体目录]
    # 字体目录默认为脚本同级 ../web/fonts;命中即打印详情并以非零码退出
    python scripts/check-font-names.py --self-test
    # 每条判据各做一份改坏的临时拷贝,必须变红;原件必须干净
"""
import glob, os, re, sys

sys.dont_write_bytecode = True  # 下面 import 同目录的 fetch_fonts,不在仓内留 __pycache__
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

import fetch_fonts as ff  # noqa: E402 —— 只用它的登记表(OUTPUTS / RENAME / PLAIN_RFN),判定谓词本文件自写

# 分发文件 -> 上游保留字体名(RFN)。None = 上游版权行不含 "with Reserved Font Name",
# 名字不受 §3 限制。逐家族核验依据见 THIRD-PARTY-NOTICES.md 的字体表与「RFN 逐家族核验」。
RESERVED = {
    "SpaceGrotesk.woff2": None,      # Space Grotesk:无 RFN,二进制原样分发
    "BridgeSans.woff2":   "Source",  # Source Sans 3 子集,已按 §3 改名为 Bridge Sans
    "BridgeMono.woff2":   None,      # DM Mono 子集:无 RFN;仍改名为 Bridge Mono,判据 3 守「改干净」
    "NotoSansSC.woff2":   "Source",  # 分发名与 name 表本就不含它;断言守住不回归
}

# 改了名的分发文件 -> (分发族名, 上游族名):判据 3 / 6 只看这张表决定管哪些文件。与 fetch_fonts.RENAME 各写一份,
# registry_problems() 要求两边一一对应、两个族名一致:RENAME 里删掉一项或改掉族名,门禁判红而不是少查一款字体。
RENAMED = {
    "BridgeSans.woff2": ("Bridge Sans", "Source Sans"),
    "BridgeMono.woff2": ("Bridge Mono", "DM Mono"),
}

# 判据 7:只裁字形、不改名的本地子集 -> 上游的值(钉死的 NotoSansSC[wght].ttf 实测)。独立写一份,不从生成侧推
UPSTREAM_LAYOUT = {
    "NotoSansSC.woff2": {
        "names": {1: "Noto Sans SC Thin", 4: "Noto Sans SC Thin", 6: "NotoSansSC-Thin", 16: "Noto Sans SC", 17: "Thin"},
        "hhea ascender / descender / lineGap": (1160, -288, 0),
        "OS/2 sTypoAscender / sTypoDescender / sTypoLineGap": (880, -120, 0),
        "OS/2 usWinAscent / usWinDescent": (1160, 288),
        "可变轴 (标签, 最小, 默认, 最大)": [("wght", 100, 100, 900)],
    },
}

# 呈现名:家族 / 子族 / 唯一 ID / 全名 / PostScript 名 / Mac 全名 / 排版家族与子族 / WWS 家族与子族 /
# 可变字体 PostScript 名前缀。判据 2 覆盖的是它的超集(署名以外的全部记录),这里列出来供报错与文档引用。
PRESENTED_IDS = (1, 2, 3, 4, 6, 16, 17, 18, 21, 22, 25)
# 署名记录(与 fetch_fonts.py 的 NAME_IDS_ATTRIBUTION 同义,改一处要同步另一处)
ATTRIBUTION_IDS = (0, 7, 13, 14)
# 判据 6:改名字体的垂直度量 = 上一代 Bridge Sans / Bridge Mono 子集的 (ascender, descender, lineGap)。
# 与 fetch_fonts.LINE_METRICS 同值,这里独立写一份:要的是「与改前一致」,不是「与生成脚本一致」。
LINE_METRICS = (1025, -275, 0)
USE_TYPO_METRICS = 1 << 7
MVAR_VERTICAL_TAGS = {"hasc", "hdsc", "hlgp", "hcla", "hcld"}
NOTICES = os.path.join(ROOT, "THIRD-PARTY-NOTICES.md")
# NOTICES 里「分发文件 nameID 0」那张表:标记所在的列表项之后、下一个同级或更外层列表项之前的第一张表
NAMEID0_MARKER = "**分发文件 nameID 0**"
NAMEID0_ROW = re.compile(r"^\|\s*`web/fonts/([^`|]+)`\s*\|\s*`([^`]*)`\s*\|$")


def nameid0_table(notices):
    """截出 NOTICES 的「分发文件 nameID 0」表,返回 ({文件名: {版权行, ...}}, 问题列表)。

    fail-closed:找不到标记、标记下没有表、表头之后有不合格式的行,都记为问题;表为空同样是问题。
    """
    lines = notices.splitlines()
    start = next((i for i, l in enumerate(lines) if NAMEID0_MARKER in l), None)
    if start is None:
        return {}, ["THIRD-PARTY-NOTICES.md 里找不到 %s 表" % NAMEID0_MARKER]
    indent = len(lines[start]) - len(lines[start].lstrip())
    table, rows = [], {}
    for line in lines[start + 1:]:
        s = line.strip()
        if s.startswith("|"):
            table.append(s)
            continue
        if table:
            break  # 表结束
        if s and len(line) - len(line.lstrip()) <= indent:
            break  # 表还没出现就到了下一个同级 / 外层条目
    problems = []
    if len(table) < 3:
        problems.append("THIRD-PARTY-NOTICES.md 的 %s 下面没有表(或表里没有数据行)" % NAMEID0_MARKER)
    for row in table[2:]:  # 跳过表头与分隔行
        m = NAMEID0_ROW.match(row)
        if not m:
            problems.append("THIRD-PARTY-NOTICES.md 的 nameID 0 表有一行格式不对(应为 | `web/fonts/<文件>` | `<版权行>` |): %r"
                            % row)
            continue
        rows.setdefault(m.group(1), set()).add(m.group(2))
    return rows, problems


def squash(text):
    """只留字母和数字、忽略大小写的比较形式(空白、连字符、下划线、点号等一律去掉)。"""
    return re.sub(r"[\W_]+", "", text.casefold())


def metric_problems(fname, font):
    """判据 6:改名字体的垂直度量。"""
    out = []
    asc, desc, _gap = LINE_METRICS
    hhea, os2 = font["hhea"], font["OS/2"]
    for what, got in (("hhea ascender / descender / lineGap", (hhea.ascent, hhea.descent, hhea.lineGap)),
                      ("OS/2 sTypoAscender / sTypoDescender / sTypoLineGap",
                       (os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap))):
        if got != LINE_METRICS:
            out.append("%s 的 %s 应为 %s(上一代子集的值,中文界面行高与基线不变靠它),实际 %s"
                       % (fname, what, LINE_METRICS, got))
    if os2.version < 4 or not os2.fsSelection & USE_TYPO_METRICS:
        out.append("%s 的 OS/2 fsSelection 没置 USE_TYPO_METRICS(version %d,fsSelection 0x%04X)"
                   % (fname, os2.version, os2.fsSelection))
    if os2.usWinAscent < asc or os2.usWinDescent < -desc:
        out.append("%s 的 OS/2 usWinAscent / usWinDescent 应不小于 %d / %d,实际 %d / %d"
                   % (fname, asc, -desc, os2.usWinAscent, os2.usWinDescent))
    if "MVAR" in font:
        tags = sorted({r.ValueTag for r in font["MVAR"].table.ValueRecord} & MVAR_VERTICAL_TAGS)
        if tags:
            out.append("%s 的 MVAR 带纵向度量的变化量 %s(各字重行高会不同)" % (fname, tags))
    return out


def upstream_layout_problems(fname, font, by_id):
    """判据 7:只裁字形的字体,署名、呈现名、垂直度量与可变轴都与上游相同。"""
    hhea, os2, want = font["hhea"], font["OS/2"], UPSTREAM_LAYOUT[fname]
    out = ["%s 缺 nameID %d:只裁字形的子集应逐字保留上游的署名记录" % (fname, nid)
           for nid in ATTRIBUTION_IDS if not any(v.strip() for v in by_id.get(nid, ()))]
    out += ["%s nameID %d 应为上游的 %r,实际 %r" % (fname, nid, v, sorted(by_id.get(nid, ())))
            for nid, v in sorted(want["names"].items()) if by_id.get(nid, set()) != {v}]
    got = {
        "hhea ascender / descender / lineGap": (hhea.ascent, hhea.descent, hhea.lineGap),
        "OS/2 sTypoAscender / sTypoDescender / sTypoLineGap":
            (os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap),
        "OS/2 usWinAscent / usWinDescent": (os2.usWinAscent, os2.usWinDescent),
        "可变轴 (标签, 最小, 默认, 最大)":
            [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in font["fvar"].axes] if "fvar" in font else [],
    }
    return out + ["%s 的 %s 应与上游相同 %s,实际 %s" % (fname, k, want[k], v) for k, v in got.items() if v != want[k]]


def referenced_ids(font):
    ids = set()
    if "fvar" in font:
        for a in font["fvar"].axes:
            ids.add(a.axisNameID)
        for inst in font["fvar"].instances:
            ids.add(inst.subfamilyNameID)
            if inst.postscriptNameID not in (None, 0xFFFF):
                ids.add(inst.postscriptNameID)
    if "STAT" in font:
        st = font["STAT"].table
        if getattr(st, "ElidedFallbackNameID", None) is not None:
            ids.add(st.ElidedFallbackNameID)
        for a in (st.DesignAxisRecord.Axis if st.DesignAxisRecord else []):
            ids.add(a.AxisNameID)
        for v in (st.AxisValueArray.AxisValue if st.AxisValueArray else []):
            ids.add(v.ValueNameID)
    return ids


def registry_problems(reserved, renamed):
    out = []
    want = set(ff.OUTPUTS)
    out += ["%s:fetch_fonts.OUTPUTS 产出它,RESERVED 没登记" % f for f in sorted(want - set(reserved))]
    out += ["%s:RESERVED 登记了,fetch_fonts.OUTPUTS 不产出" % f for f in sorted(set(reserved) - want)]
    for f, spec in sorted(ff.RENAME.items()):
        if f not in want:
            out.append("%s:fetch_fonts.RENAME 登记了,OUTPUTS 不产出" % f)
        elif reserved.get(f) != spec.rfn:
            out.append("%s:RESERVED 的保留字体名 %r 与 fetch_fonts.RENAME 的 %r 不一致" % (f, reserved.get(f), spec.rfn))
    out += ["%s:本脚本 RENAMED 登记为改名字体,fetch_fonts.RENAME 没有(判据 3 / 6 会对它失效)" % f
            for f in sorted(set(renamed) - set(ff.RENAME))]
    out += ["%s:fetch_fonts.RENAME 登记了改名,本脚本 RENAMED 没有" % f for f in sorted(set(ff.RENAME) - set(renamed))]
    for f in sorted(set(renamed) & set(ff.RENAME)):
        spec = ff.RENAME[f]
        if (spec.family, spec.upstream) != tuple(renamed[f]):
            out.append("%s:fetch_fonts.RENAME 的分发族名 / 上游族名 %r 与本脚本 RENAMED 的 %r 不一致"
                       % (f, (spec.family, spec.upstream), tuple(renamed[f])))
    for f in sorted(renamed):
        kind = ff.OUTPUTS.get(f, (None,))[0]
        if kind != "local":
            out.append("%s:改名字体须本地子集化(fetch_fonts.OUTPUTS 的 kind 应为 'local',实际 %r)" % (f, kind))
    for f in sorted(set(UPSTREAM_LAYOUT) | set(ff.PLAIN_RFN)):
        if f not in UPSTREAM_LAYOUT or f not in ff.PLAIN_RFN:
            out.append("%s:只裁字形的字体要同时登记在本脚本 UPSTREAM_LAYOUT 与 fetch_fonts.PLAIN_RFN" % f)
        elif ff.PLAIN_RFN[f] != reserved.get(f):
            out.append("%s:RESERVED 的保留字体名 %r 与 fetch_fonts.PLAIN_RFN 的 %r 不一致" % (f, reserved.get(f), ff.PLAIN_RFN[f]))
    for f, (kind, _spec) in sorted(ff.OUTPUTS.items()):
        if (kind == "local") != (f in renamed or f in UPSTREAM_LAYOUT):
            out.append("%s:OUTPUTS 的 kind 是 %r,与登记不符(本地子集化的文件须登记在 RENAMED 或 UPSTREAM_LAYOUT,"
                       "其余不许登记)" % (f, kind))
    return out


def font_problems(fname, font, reserved, nameid0, renamed=None):
    """nameid0 = nameid0_table() 截出的 {文件名: {版权行}};renamed 缺省为 RENAMED。"""
    renamed = RENAMED if renamed is None else renamed
    out = []
    recs = [(r.nameID, r.platformID, r.platEncID, r.langID, r.toUnicode()) for r in font["name"].names]
    by_id = {}
    for nid, _p, _e, _l, val in recs:
        by_id.setdefault(nid, set()).add(val)

    rfn = reserved.get(fname)
    if rfn:
        needle = rfn.casefold()
        for nid, pid, eid, lid, val in recs:
            if nid in ATTRIBUTION_IDS:
                continue
            if needle in val.casefold():  # 双侧 casefold:"source"/"SOURCE" 同样命中
                kind = "呈现名" if nid in PRESENTED_IDS else "name 记录"
                out.append("%s %s nameID %d (platform %d/%d lang %d) 仍含保留字体名 %r: %r"
                           % (fname, kind, nid, pid, eid, lid, rfn, val))

    spec = ff.RENAME.get(fname)
    if fname in renamed and spec is None:
        out.append("%s 登记为改名字体(RENAMED),fetch_fonts.RENAME 却没有它的改名登记,判据 3 无从核对" % fname)
    # 上游族名取本脚本 RENAMED 的登记,只有 RENAMED 没登记这个文件时才退回 RENAME 的(那时登记表检查已经判红)
    upstream = renamed[fname][1] if fname in renamed else spec.upstream if spec else None
    if upstream:
        for nid, pid, eid, lid, val in recs:
            if nid not in ATTRIBUTION_IDS and squash(upstream) in squash(val):
                out.append("%s nameID %d (platform %d/%d lang %d) 残留上游族名 %r: %r"
                           % (fname, nid, pid, eid, lid, upstream, val))
    if spec:
        ribbi = spec.style in ("Regular", "Bold", "Italic", "Bold Italic")
        full = "%s %s" % (spec.family, spec.style)
        want = {1: spec.family if ribbi else full, 2: spec.style if ribbi else "Regular", 4: full,
                6: "%s-%s" % (spec.ps_prefix, spec.style.replace(" ", ""))}
        if not ribbi or 16 in by_id or 17 in by_id:
            want.update({16: spec.family, 17: spec.style})
        if 25 in by_id:
            want[25] = spec.ps_prefix
        for nid, expect in sorted(want.items()):
            if by_id.get(nid, set()) != {expect}:
                out.append("%s nameID %d 应为 %r,实际 %r" % (fname, nid, expect, sorted(by_id.get(nid, ()))))
        if "fvar" in font:
            for inst in font["fvar"].instances:
                if inst.postscriptNameID in (None, 0xFFFF):
                    continue
                for v in by_id.get(inst.postscriptNameID, ()):
                    if not v.startswith(spec.ps_prefix + "-"):
                        out.append("%s 命名实例 PostScript 名(nameID %d)应以 %r 开头: %r"
                                   % (fname, inst.postscriptNameID, spec.ps_prefix + "-", v))
    if fname in renamed or spec:
        for nid, what in ((0, "版权"), (13, "许可证声明"), (14, "许可证网址")):
            if not any(v.strip() for v in by_id.get(nid, ())):
                out.append("%s 缺 nameID %d(%s),OFL-1.1 §2 要求随分发保留" % (fname, nid, what))
        out += metric_problems(fname, font)
    if fname in UPSTREAM_LAYOUT:
        out += upstream_layout_problems(fname, font, by_id)

    dangling = sorted(referenced_ids(font) - set(by_id))
    if dangling:
        out.append("%s fvar/STAT 引用的 nameID %s 在 name 表里不存在" % (fname, dangling))

    if not by_id.get(0):
        out.append("%s 没有 nameID 0(版权行)" % fname)
    got, listed = by_id.get(0, set()), nameid0.get(fname)
    if listed is None:
        out.append("%s 不在 THIRD-PARTY-NOTICES.md 的「分发文件 nameID 0」表里" % fname)
    else:
        for val in sorted(got - listed):
            out.append("%s 的 nameID 0 与 THIRD-PARTY-NOTICES.md「分发文件 nameID 0」表里那一格不逐字相等:"
                       "字体里 %r,表里 %r" % (fname, val, sorted(listed)))
        for val in sorted(listed - got):
            out.append("%s:THIRD-PARTY-NOTICES.md「分发文件 nameID 0」表里登记的 %r 不是该字体的 nameID 0" % (fname, val))
    return out


def find_problems(font_dir, notices, reserved=None, log=print, renamed=None):
    from fontTools.ttLib import TTFont

    reserved = RESERVED if reserved is None else reserved
    renamed = RENAMED if renamed is None else renamed
    problems = registry_problems(reserved, renamed)
    nameid0, table_problems = nameid0_table(notices)
    problems += table_problems
    for extra in sorted(set(nameid0) - set(reserved)):
        problems.append("THIRD-PARTY-NOTICES.md「分发文件 nameID 0」表里有未登记的文件 %s" % extra)
    # 目录里出现未登记的字体 = 覆盖缺口(新增家族没登记 RFN),同样 fail-closed。
    present = {os.path.basename(p) for p in glob.glob(os.path.join(font_dir, "*.woff2"))}
    for extra in sorted(present - set(reserved)):
        problems.append("%s 未登记 RFN(补进本脚本的 RESERVED、fetch_fonts.py 与 THIRD-PARTY-NOTICES.md)" % extra)
    for fname in sorted(reserved):
        path = os.path.join(font_dir, fname)
        if fname not in present:
            problems.append("%s 不存在于 %s" % (fname, font_dir))
            continue
        with TTFont(path) as font:  # 用完就关:Windows 上还开着的文件会让临时目录删不掉
            got = font_problems(fname, font, reserved, nameid0, renamed)
        problems += got
        if not got:
            rfn, names = reserved[fname], renamed.get(fname)
            log("OK   %-20s %s%s;nameID 0 已登记" % (
                fname,
                "署名以外的 name 记录均不含 %r" % rfn if rfn else "上游无保留字体名",
                ";已改名为 %r,不残留 %r;垂直度量 %d / %d / %d" % (tuple(names) + LINE_METRICS)
                if names else ";署名、呈现名、垂直度量与可变轴同上游" if fname in UPSTREAM_LAYOUT else ""))
    return problems


def read_notices(path=NOTICES):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def self_test():
    """每条判据各做一份改坏的临时拷贝,必须变红;原件与两个正例必须干净。"""
    import shutil, tempfile
    from fontTools.ttLib import TTFont

    font_dir = os.path.join(ROOT, "web", "fonts")
    notices = read_notices()
    quiet = lambda *_a: None
    fails = []
    if find_problems(font_dir, notices, log=quiet):
        fails.append("仓内字体应当干净")

    def run(fname=None, edit=None, notices_text=None, reserved=None, extra_file=None, renamed=None):
        tmp = tempfile.mkdtemp(prefix="bridge-font-names-")
        try:
            for f in RESERVED:
                shutil.copy(os.path.join(font_dir, f), tmp)
            if extra_file:
                shutil.copy(os.path.join(font_dir, "BridgeMono.woff2"), os.path.join(tmp, extra_file))
            if edit:
                font = TTFont(os.path.join(tmp, fname))
                try:
                    edit(font)
                    font.flavor = "woff2"
                    font.save(os.path.join(tmp, fname))
                finally:
                    font.close()
            return find_problems(tmp, notices if notices_text is None else notices_text, reserved, log=quiet,
                                 renamed=renamed)
        finally:
            try:
                shutil.rmtree(tmp)
            except OSError as exc:
                print("临时目录没清掉:%s" % exc, file=sys.stderr)

    def set_name(nid, value):
        def edit(font):
            name = font["name"]
            recs = [r for r in name.names if r.nameID == nid]
            for r in recs:
                name.setName(value, r.nameID, r.platformID, r.platEncID, r.langID)
            if not recs:
                name.setName(value, nid, 3, 1, 0x409)
        return edit

    def drop_name(nid):
        def edit(font):
            font["name"].names = [r for r in font["name"].names if r.nameID != nid]
        return edit

    def set_attr(table, **values):
        def edit(font):
            for k, v in values.items():
                setattr(font[table], k, v)
        return edit

    def clear_use_typo(font):
        font["OS/2"].fsSelection &= ~USE_TYPO_METRICS

    def mvar_adds_hasc(font):
        import copy
        recs = font["MVAR"].table.ValueRecord
        rec = copy.deepcopy(recs[0])  # 借现有记录的变化量索引,只把标签改成 hasc(typo ascender)
        rec.ValueTag = "hasc"
        recs.append(rec)
        recs.sort(key=lambda r: r.ValueTag)
        font["MVAR"].table.ValueRecordCount = len(recs)

    def narrow_axis(font):
        font["fvar"].axes[0].maxValue = 700

    sans_ps_medium = None
    with TTFont(os.path.join(font_dir, "BridgeSans.woff2")) as f:
        for inst in f["fvar"].instances:
            if inst.coordinates.get("wght") == 500:
                sans_ps_medium, sans_sub_medium = inst.postscriptNameID, inst.subfamilyNameID
        stat_value_id = f["STAT"].table.AxisValueArray.AxisValue[0].ValueNameID
        sans_copyright = f["name"].getDebugName(0)

    cases = [
        ("Bridge Sans 族名改回上游名", "BridgeSans.woff2", set_name(1, "Source Sans 3")),
        ("Bridge Sans 子族名带 RFN", "BridgeSans.woff2", set_name(2, "Source Regular")),
        ("Bridge Sans nameID 25 漂回上游前缀", "BridgeSans.woff2", set_name(25, "SourceSans3Upright")),
        ("Bridge Sans 新增 WWS 家族名 nameID 21 带上游名", "BridgeSans.woff2", set_name(21, "Source Sans 3")),
        ("Bridge Sans 命名实例 PostScript 名漂回上游名", "BridgeSans.woff2",
         set_name(sans_ps_medium, "SourceSans3VF-Medium")),
        ("Bridge Sans STAT 轴值名带 RFN", "BridgeSans.woff2", set_name(stat_value_id, "Source Regular")),
        ("Bridge Sans 缺许可证声明 nameID 13", "BridgeSans.woff2", drop_name(13)),
        ("Bridge Sans 命名实例的子族名被删(fvar 引用悬空)", "BridgeSans.woff2", drop_name(sans_sub_medium)),
        ("Bridge Sans 版权行被改", "BridgeSans.woff2", set_name(0, "Copyright 1999 Nobody")),
        # 截短的版权行仍是 NOTICES 全文的子串,只有逐格比对才抓得到
        ("Bridge Sans 版权行被截掉保留字体名那半句", "BridgeSans.woff2", set_name(0, "© 2023 Adobe (http://www.adobe.com/)")),
        ("Bridge Mono 版权行被截掉网址", "BridgeMono.woff2", set_name(0, "Copyright 2020 The DM Mono Project Authors")),
        ("Bridge Mono PostScript 名漂回上游名", "BridgeMono.woff2", set_name(6, "DMMono-Medium")),
        ("Bridge Mono 唯一 ID 残留不带空格的上游名", "BridgeMono.woff2", set_name(3, "1.000;CF;DMMono-Medium")),
        ("Bridge Mono 唯一 ID 残留带连字符的上游名", "BridgeMono.woff2", set_name(3, "1.000;COLO;DM-Mono-Medium")),
        ("Bridge Mono 某条厂商记录用下划线写上游名", "BridgeMono.woff2", set_name(10, "DM_Mono by Colophon")),
        ("Bridge Sans hhea ascender 回到上游值", "BridgeSans.woff2", set_attr("hhea", ascent=1000)),
        ("Bridge Sans typo descender 回到上游值", "BridgeSans.woff2", set_attr("OS/2", sTypoDescender=-326)),
        ("Bridge Mono hhea lineGap 非 0", "BridgeMono.woff2", set_attr("hhea", lineGap=90)),
        ("Bridge Mono 没置 USE_TYPO_METRICS", "BridgeMono.woff2", clear_use_typo),
        ("Bridge Mono usWinDescent 小于 275", "BridgeMono.woff2", set_attr("OS/2", usWinDescent=250)),
        ("Bridge Sans MVAR 带 typo ascender 的变化量", "BridgeSans.woff2", mvar_adds_hasc),
        ("Bridge Mono 排版族名 nameID 16 漂回上游名", "BridgeMono.woff2", set_name(16, "DM Mono")),
        ("Bridge Mono 族名不是登记名", "BridgeMono.woff2", set_name(1, "Bridge Mono")),
        ("Bridge Mono 某条厂商记录提到上游名", "BridgeMono.woff2", set_name(10, "DM Mono by Colophon")),
        ("Noto Sans SC 族名含 RFN", "NotoSansSC.woff2", set_name(1, "Source Han Sans SC")),
        ("Noto Sans SC 非呈现名记录含 RFN", "NotoSansSC.woff2", set_name(5, "Version 2.004;Source")),
        ("Noto Sans SC 缺商标声明 nameID 7", "NotoSansSC.woff2", drop_name(7)),
        ("Noto Sans SC 缺许可证声明 nameID 13", "NotoSansSC.woff2", drop_name(13)),
        ("Noto Sans SC 族名不是上游名", "NotoSansSC.woff2", set_name(1, "Foo")),
        ("Noto Sans SC hhea ascender 被改", "NotoSansSC.woff2", set_attr("hhea", ascent=1025)),
        ("Noto Sans SC typo ascender 被改", "NotoSansSC.woff2", set_attr("OS/2", sTypoAscender=1025)),
        ("Noto Sans SC 的 wght 轴被收窄", "NotoSansSC.woff2", narrow_axis),
    ]
    for label, fname, edit in cases:
        if not run(fname, edit):
            fails.append("%s:应当变红却没有" % label)
    # 署名记录不参与名字断言:nameID 7 的商标声明写着 "Source",改写成别的商标措辞也不应变红
    if run("BridgeSans.woff2", set_name(7, "Source is a trademark of Adobe.")):
        fails.append("nameID 7 的商标声明不应触发保留字体名 / 上游族名判据")
    # Bridge Mono 原样经 fontTools 存一遍不应变红:上面 Bridge Mono 的坏样例变红是因为改坏的那一处,不是存盘本身
    if run("BridgeMono.woff2", lambda _font: None):
        fails.append("Bridge Mono 原样存一遍就变红(坏样例因此失去意义)")
    if run("NotoSansSC.woff2", lambda _font: None):
        fails.append("Noto Sans SC 原样存一遍就变红(坏样例因此失去意义)")
    mono_row = re.compile(r"^[ \t]*\|[ \t]*`web/fonts/BridgeMono\.woff2`[ \t]*\|.*\n", re.M)
    first_row = re.compile(r"^([ \t]*\|[ \t]*)`(web/fonts/[^`]+)`", re.M)
    notices_cases = [
        ("THIRD-PARTY-NOTICES.md 少登记 Bridge Sans 的版权行", notices.replace(sans_copyright, "")),
        # 这一行删了,Bridge Mono 的版权行仍出现在上面字体表的 OFL.txt 引文里:子串检查会放过,逐格比对不会
        ("nameID 0 表里只删掉 Bridge Mono 那一行", mono_row.sub("", notices, count=1)),
        ("nameID 0 表的标记被改掉(找不到表)", notices.replace(NAMEID0_MARKER, "**分发文件版权行**")),
        ("nameID 0 表有一行格式不对(文件名没加反引号)", first_row.sub(r"\1\2", notices, count=1)),
        ("nameID 0 表里多出未登记的文件", mono_row.sub(
            lambda m: m.group(0) + m.group(0).replace("BridgeMono.woff2", "Extra.woff2"), notices, count=1)),
    ]
    for label, text in notices_cases:
        if text == notices:
            fails.append("%s:样例没改到 NOTICES(自测本身失效)" % label)
        elif not run(notices_text=text):
            fails.append("%s:应当变红却没有" % label)
    if mono_row.search(notices) is None or "Copyright 2020 The DM Mono Project Authors" not in mono_row.sub("", notices, count=1):
        fails.append("Bridge Mono 删行样例的前提不成立(版权行应在别处仍出现),自测需要更新")
    if not run(extra_file="Extra.woff2"):
        fails.append("目录里多一个未登记的 woff2:应当变红却没有")
    if not run(reserved={k: v for k, v in RESERVED.items() if k != "BridgeMono.woff2"}):
        fails.append("RESERVED 漏登记 fetch_fonts.OUTPUTS 的一个文件:应当变红却没有")
    if not run(reserved=dict(RESERVED, **{"BridgeSans.woff2": None})):
        fails.append("RESERVED 与 fetch_fonts.RENAME 的保留字体名不一致:应当变红却没有")

    # 判据 3 / 6 的适用范围不能被生成侧的登记表悄悄关掉:临时改 fetch_fonts 的 RENAME / OUTPUTS,用仓内原件跑,必须变红
    def run_with(attr, value):
        saved = getattr(ff, attr)
        setattr(ff, attr, value)
        try:
            return run()
        finally:
            setattr(ff, attr, saved)

    def without(table, key):
        return {k: v for k, v in table.items() if k != key}

    registry_cases = [
        ("fetch_fonts.RENAME 删掉 Bridge Mono(判据 3 / 6 会对它失效)", "RENAME", without(ff.RENAME, "BridgeMono.woff2")),
        ("fetch_fonts.RENAME 删掉 Bridge Sans", "RENAME", without(ff.RENAME, "BridgeSans.woff2")),
        ("fetch_fonts.RENAME 把 Bridge Mono 的上游族名改成别的(残留检查失去意义)", "RENAME",
         dict(ff.RENAME, **{"BridgeMono.woff2": ff.RENAME["BridgeMono.woff2"]._replace(upstream="Other Mono")})),
        ("fetch_fonts.OUTPUTS 把 Bridge Mono 改成 Google 接口子集(不改名、不写度量)", "OUTPUTS",
         dict(ff.OUTPUTS, **{"BridgeMono.woff2": ("google", ("DM Mono:wght@500", ff.LATIN))})),
        ("fetch_fonts.OUTPUTS 把 Noto Sans SC 改回 Google 接口子集(来源不再钉死)", "OUTPUTS",
         dict(ff.OUTPUTS, **{"NotoSansSC.woff2": ("google", ("Noto Sans SC:wght@400..700", ff.LATIN))})),
        ("fetch_fonts.PLAIN_RFN 删掉 Noto Sans SC", "PLAIN_RFN", without(ff.PLAIN_RFN, "NotoSansSC.woff2")),
    ]
    for label, attr, value in registry_cases:
        if not run_with(attr, value):
            fails.append("%s:应当变红却没有" % label)
    if not run(renamed=without(RENAMED, "BridgeSans.woff2")):
        fails.append("本脚本 RENAMED 漏登记 fetch_fonts.RENAME 的一个文件:应当变红却没有")
    if fails:
        for f in fails:
            print("[FAIL] 自测:" + f)
        return 1
    print("[PASS] check-font-names 自测通过(坏样例 %d、正例 4)" % (len(cases) + len(notices_cases) + len(registry_cases) + 4))
    return 0


def main(argv):
    try:
        from fontTools.ttLib import TTFont  # noqa: F401
        import brotli  # noqa: F401 —— 缺它时 TTFont 打开 woff2 才报错,提前暴露
    except ImportError as exc:
        sys.exit("!! 依赖缺失(%s):pip install fonttools brotli(缺依赖必须判红,不能判绿)" % exc)
    if "--self-test" in argv:
        return self_test()
    args = [a for a in argv if not a.startswith("--")]
    unknown = [a for a in argv if a.startswith("--")]
    if unknown or len(args) > 1:
        sys.exit("!! 用法:python scripts/check-font-names.py [字体目录] | --self-test")
    font_dir = os.path.abspath(args[0] if args else os.path.join(ROOT, "web", "fonts"))
    problems = find_problems(font_dir, read_notices())
    if problems:
        print("")
        for p in problems:
            print("!! " + p)
        sys.exit("字体 name 表断言失败(%d 项);重新生成见 web/fonts/README.md" % len(problems))
    print("-> %s:name 表全部通过 OFL-1.1 §2/§3 与改名断言(呈现名 nameID %s 及其余非署名记录),"
          "改名字体的垂直度量与上一代子集相同" % (font_dir, "/".join(str(i) for i in PRESENTED_IDS)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
