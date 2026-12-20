# -*- coding: utf-8 -*-
# Copyright (c) 2026 Synchain
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""字体子集缺字门禁：界面要上屏的字符，分发的 woff2 里必须有字形。

为什么要有这道门：词条改了而子集没重跑，新字上屏就落到系统字体或方块，人眼审 PR diff 看不出
「这个字字体里没有」。所以由脚本用 fontTools 读 woff2 的 cmap，逐字核对。

判据：
  1. 拉丁两款（Bridge Sans、Bridge Mono，即 fetch_fonts.OUTPUTS 里本地子集化的文件）**各自**覆盖
     fetch_fonts.bridge_latin_charset()：固定字符表（原 LATIN + issue #85 的法文排版字符）∪ 界面文案里出现的
     全部非汉字字符。文案从 web/ 的 html 文本节点与 placeholder/alt/value/label 属性、js 字符串字面量（含模板串）、css 字符串里提取，
     注释、正则字面量、<title>、title 提示框与 aria-* 不算（它们不经页面字体上屏；提取器见 fetch_fonts.ui_chars，生成侧用同一份定义，本脚本 --self-test 单独验它）。
     缺任何一个都判红，打印缺的码位与它出自哪个文件。
  2. 界面文案里的汉字与全角标点由 Noto Sans SC 提供。现有 NotoSansSC.woff2 子集缺的字登记在
     KNOWN_NOTO_GAPS（这些字目前回退到系统中文字体，改前改后一致）；出现登记之外的新缺字判红；
     登记的字已经有字形、或已不再被文案使用，也判红（白名单自己保鲜，不许只增不减）。
  3. 源码读不懂（未闭合的字符串 / 注释 / 模板串、不认识的 <script type>）判红：宁可报错，也不漏字。

依赖:
    fontTools + brotli（woff2 解压必需）：`pip install fonttools brotli`；缺依赖判红，不是跳过。

用法:
    python scripts/check-font-coverage.py               缺字即非零退出
    python scripts/check-font-coverage.py --self-test   提取器样例 + 改坏的临时拷贝必须变红，原件必须干净
"""
import os
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True  # 下面 import 同目录的 fetch_fonts，不在仓内留 __pycache__
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

try:
    from fontTools.ttLib import TTFont
    import brotli  # noqa: F401 —— 缺它时 TTFont 打开 woff2 才报错，提前暴露
except ImportError as exc:
    sys.exit("!! 依赖缺失（%s）：pip install fonttools brotli（缺依赖必须判红，不能判绿）" % exc)

import fetch_fonts as ff  # noqa: E402

# 文件名的真源在 fetch_fonts.py（产出这些文件的一侧），这里只派生
LATIN_FONTS = sorted(f for f, (kind, _spec) in ff.OUTPUTS.items() if kind == "local")
CJK_FONT = "NotoSansSC.woff2"

# 现有 NotoSansSC.woff2 子集没有、界面文案却用到的字（缩放档位与确认弹窗、缓冲延迟、等待连接等后加文案）。
# 这些字目前由字体栈回退到宿主系统中文字体显示；重生成 Noto 子集补齐后从这里删掉（本脚本会提醒）。
KNOWN_NOTO_GAPS = "一上个保冲动取后启复寸尺已恢持接放此消界秒缓缩自连面？"


def cmap_of(path):
    with TTFont(path, lazy=True) as f:  # 用完就关：Windows 上还开着的文件会让临时目录删不掉
        return set(f.getBestCmap())


def fmt(chars, sources=None):
    out = []
    for c in sorted(chars):
        where = ""
        if sources is not None:
            where = "（%s）" % ", ".join(sorted(sources.get(c, ()))) if c in sources else "（固定字符表）"
        out.append("U+%04X %r%s" % (ord(c), c, where))
    return "\n       ".join(out)


def find_problems(root=ROOT, fonts_dir=None, known_gaps=KNOWN_NOTO_GAPS, log=print):
    fonts_dir = fonts_dir or os.path.join(root, "web", "fonts")
    problems = []
    missing_files = [f for f in LATIN_FONTS + [CJK_FONT] if not os.path.isfile(os.path.join(fonts_dir, f))]
    if missing_files:
        return ["web/fonts/ 缺文件：%s" % ", ".join(missing_files)]
    if not LATIN_FONTS:
        return ["fetch_fonts.OUTPUTS 里没有本地子集化的拉丁字体：判据 1 无对象，不能判绿"]
    try:
        chars = ff.ui_chars(root)
    except ff.ExtractError as exc:
        return ["界面文案提取失败：%s" % exc]
    required = ff.bridge_latin_charset(root, chars)
    for fname in LATIN_FONTS:
        have = cmap_of(os.path.join(fonts_dir, fname))
        gap = {c for c in required if ord(c) not in have}
        if gap:
            problems.append("%s 缺 %d 个必需字符：\n       %s" % (fname, len(gap), fmt(gap, chars)))
        else:
            log("OK   %-20s 覆盖必需的 %d 个拉丁字符" % (fname, len(required)))

    cjk = {c for c in chars if ff.is_cjk(c) and ff.usable(c)}
    noto = cmap_of(os.path.join(fonts_dir, CJK_FONT))
    known = set(known_gaps)
    gaps = {c for c in cjk if ord(c) not in noto}
    new = gaps - known
    if new:
        problems.append("%s 缺 %d 个界面用到的汉字 / 全角标点（不在 KNOWN_NOTO_GAPS 里）：\n       %s"
                        % (CJK_FONT, len(new), fmt(new, chars)))
    stale = [c for c in sorted(known) if ord(c) in noto]
    unused = [c for c in sorted(known) if c not in cjk and ord(c) not in noto]
    if stale:
        problems.append("KNOWN_NOTO_GAPS 里这些字现在有字形了，请删掉：%s" % "".join(stale))
    if unused:
        problems.append("KNOWN_NOTO_GAPS 里这些字已不再被界面文案使用，请删掉：%s" % "".join(unused))
    if not (new or stale or unused):
        log("OK   %-20s 覆盖界面的 %d 个汉字 / 全角标点中的 %d 个；其余 %d 个是登记的现有缺口（回退系统中文字体）"
            % (CJK_FONT, len(cjk), len(cjk) - len(gaps), len(gaps)))
    return problems


def _non_ascii(strings):
    return {c for s in strings for c in s if ord(c) > 0x7E}


def extractor_cases():
    """提取器样例：(说明, 函数, 源码, 期望的非 ASCII 字符集合；None 表示必须抛 ExtractError)。"""
    js = (
        "// 注释里的字不算 ⚠\n"
        "/* 块注释 ② */\n"
        "const a = 'é', b = \"\\u00ab\\u{BB}\", c = 'l\\'Ÿ';\n"
        "const re = /[\"'`]/g, d = x / y / z;\n"
        "const t = `Réel ${n > 1 ? \"«\" : `${'ÿ'}`} fin`;\n"
        "const e = '&raquo;';\n"
    )
    html_src = (
        "<!-- → 注释 -->\n"
        "<title>≥ 标题</title>\n"
        "<p title=\"‰\" class=\"≠\">Réel&nbsp;x «a»</p>\n"
        "<input placeholder=\"Ç\" aria-label=\"±\" data-x=\"≤\">\n"
        "<script>// ≈ 注释\nconst s = \"Œ\";</script>\n"
        "<style>/* ∞ */ .a::after { content: \"\\2026\"; }</style>\n"
    )
    return [
        ("JS：字符串 / 转义 / 模板串嵌套 / 正则与除号 / 实体；注释不算", ff.js_strings, js,
         {"é", "«", "»", "Ÿ", "ÿ"}),
        ("HTML：文本节点 / 实体 / 上屏属性 / 内联脚本与样式；注释、<title>、title 与 aria-* 属性不算", ff.html_strings, html_src,
         {"«", "»", "é", "\u00a0", "Ç", "Œ", "…"}),
        ("CSS：content 字符串与 \\hex 转义；注释不算", ff.css_strings, "/* ‰ */ a::before{content:'\\00ab\\0020x'}",
         {"«"}),
        ("JS：未闭合的字符串必须报错", ff.js_strings, "const a = 'é;\n", None),
        ("JS：未闭合的模板串必须报错", ff.js_strings, "const a = `é ${x}", None),
        ("HTML：不认识的 script type 必须报错", ff.html_strings, "<script type=\"text/x-tpl\">é</script>", None),
    ]


def self_test():
    fails = []
    for label, fn, src, want in extractor_cases():
        try:
            got = _non_ascii(fn(src))
        except ff.ExtractError:
            got = None
        if got != want:
            fails.append("提取器「%s」：期望 %r，实际 %r" % (label, want, got))

    quiet = lambda *_a: None
    if find_problems(log=quiet):
        fails.append("仓内字体与文案应当干净")

    fonts_dir = os.path.join(ROOT, "web", "fonts")

    def with_fonts(edit_name=None, drop=()):
        tmp = tempfile.mkdtemp(prefix="bridge-font-coverage-")
        try:
            for f in LATIN_FONTS + [CJK_FONT]:
                shutil.copy(os.path.join(fonts_dir, f), tmp)
            if edit_name:
                path = os.path.join(tmp, edit_name)
                font = TTFont(path)
                try:
                    for t in font["cmap"].tables:
                        for cp in drop:
                            t.cmap.pop(cp, None)
                    font.flavor = "woff2"
                    font.save(path)
                finally:
                    font.close()
            return find_problems(ROOT, tmp, log=quiet)
        finally:
            shutil.rmtree(tmp, onerror=lambda _f, p, e: print("临时目录没清掉：%s：%s" % (p, e[1]), file=sys.stderr))

    def with_text(append, known_gaps=KNOWN_NOTO_GAPS):
        tmp = tempfile.mkdtemp(prefix="bridge-font-coverage-")
        try:
            shutil.copytree(os.path.join(ROOT, "web"), os.path.join(tmp, "web"),
                            ignore=shutil.ignore_patterns("fonts", "juce"))
            if append:
                with open(os.path.join(tmp, "web", "i18n.js"), "a", encoding="utf-8") as f:
                    f.write("\n" + append + "\n")
            return find_problems(tmp, fonts_dir, known_gaps, log=quiet)
        finally:
            shutil.rmtree(tmp, onerror=lambda _f, p, e: print("临时目录没清掉：%s：%s" % (p, e[1]), file=sys.stderr))

    first, second = LATIN_FONTS[0], LATIN_FONTS[-1]
    bad = [
        ("%s 删掉 é 的字形映射" % first, lambda: with_fonts(first, (0xE9,))),
        ("%s 删掉 U+202F 的映射" % second, lambda: with_fonts(second, (0x202F,))),
        ("%s 删掉一个固定字符表里的字符（U+2212）" % first, lambda: with_fonts(first, (0x2212,))),
        ("界面文案新增一个子集外的拉丁字符 ŷ", lambda: with_text("export const X = \"ŷ\";")),
        ("界面文案新增一个 Noto 子集外的汉字 龘", lambda: with_text("export const X = \"龘\";")),
        ("界面文案里出现读不懂的源码（未闭合的字符串）", lambda: with_text("export const X = \"é;")),
        ("KNOWN_NOTO_GAPS 登记了一个没人用的字", lambda: with_text(None, KNOWN_NOTO_GAPS + "龘")),
        ("KNOWN_NOTO_GAPS 漏登记一个现有缺口", lambda: with_text(None, KNOWN_NOTO_GAPS[1:])),
    ]
    for label, run in bad:
        if not run():
            fails.append("%s：应当变红却没有" % label)
    # 正例：注释里写子集外的字不影响判定
    if with_text("// 注释里的 ŷ 龘 不上屏\n/* ŷ */"):
        fails.append("注释里的字不应算进界面文案")
    if fails:
        for f in fails:
            print("[FAIL] 自测：" + f)
        return 1
    print("[PASS] check-font-coverage 自测通过（提取器样例 %d、坏样例 %d、正例 2）"
          % (len(extractor_cases()), len(bad)))
    return 0


def main(argv):
    if argv == ["--self-test"]:
        return self_test()
    if argv:
        sys.exit("!! 无法识别的参数 %s\n用法：python scripts/check-font-coverage.py [--self-test]" % " ".join(argv))
    problems = find_problems()
    if problems:
        print("")
        for p in problems:
            print("[FAIL] " + p)
        print("       修复：python scripts/fetch_fonts.py --only %s（需联网或 --cache-dir），"
              "再同步 web/fonts/README.md；见该文件「重新生成」。" % " ".join(LATIN_FONTS))
        return 1
    print("[PASS] 界面文案用到的字符在分发字体里全部有字形（拉丁两款逐款核对）")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
