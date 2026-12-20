# -*- coding: utf-8 -*-
# Copyright (c) 2026 Synchain
#
# SPDX-License-Identifier: GPL-3.0-or-later
"""生成 web/fonts/ 下的离线子集 WOFF2。

四个文件：

- Bridge Sans / Bridge Mono（拉丁正文 / 数值读数）：从钉死的上游源文件本地子集化，校验 sha256，不匹配即失败。
  - BridgeSans.woff2 = Source Sans 3 可变字体 Upright（adobe-fonts/source-sans 官方 release 3.052R 的 VF zip），
    子集保留 wght 轴并用 fontTools.varLib.instancer 收窄到 400–700（默认实例 400）；
  - BridgeMono.woff2 = DM Mono Medium（google/fonts 固定提交的静态 500）；上游没有 U+202F（窄不换行空格），
    让它指向 U+00A0 的字形，法文排版的窄空格宽度在字体栈里是确定的。
  两款都改名（见 RENAME 与 rename_font()）：Source Sans 3 的保留字体名（Reserved Font Name）是 "Source"，
  子集化 = OFL-1.1 意义上的 Modified Version，§3 禁止它使用保留字体名，且限制的是**呈现给用户的主字体名**，
  即 name 表里的家族名 / 全名 / PostScript 名，不只是文件名和 CSS family；DM Mono 没有保留字体名，改名是为了
  CSS 族名不随上游变，要改就改干净。署名记录（nameID 0 版权、7 商标、13 许可证声明、14 许可证网址）逐字保留。
  两款的垂直度量（hhea 与 OS/2 typo 的 ascender / descender / lineGap）都写成上一代子集的 1025 / -275 / 0 并置
  USE_TYPO_METRICS（见 LINE_METRICS 与 set_line_metrics()），中文界面的行盒与基线才与改前一致。
- Noto Sans SC（汉字）：同样从钉死的上游源文件（google/fonts 固定提交的可变字体）本地子集化、校验 sha256，
  但**只裁字形**：wght 轴 100–900、垂直度量、name 表都与上游一致，不改名（保留字体名 "Source" 不在其分发名里）。
- Space Grotesk：沿用 Google Fonts CSS2 `text=` 接口（Google 直接返回子集好的 WOFF2），二进制原样落盘、
  不改名（无保留字体名）。

拉丁两款的字符集 = LATIN（原有）∪ BRIDGE_TYPOGRAPHY（法文排版字符）∪ 界面文案里出现的全部非汉字字符
（ui_chars() 从 web/ 的 html 文本节点与 placeholder/alt/value/label 属性、js 字符串字面量、css 字符串里提取，注释不算）；
Noto Sans SC 的字符集 = LATIN ∪ 界面文案里出现的全部汉字与全角标点（cjk_charset()）。
scripts/check-font-coverage.py 用同一份定义逐字核对分发的 woff2。生成后对每个本地子集化的字体做 fail-closed 复核：
署名记录与上游逐字相同、字符集全覆盖、呈现名无保留字体名；改名的两款（verify_font()）再查上游族名、可变轴范围与
垂直度量等于 LINE_METRICS，不改名的 Noto（verify_plain_font()）再查可变轴与垂直度量同上游。任何一条不过都不写盘。

依赖:
    本地子集化的三款需要 fontTools + brotli（`pip install "fonttools[woff]"`）；Space Grotesk 只用标准库；
    --print-charset 与 --help 不需要第三方库。同样的源文件 + 同版本的 fontTools / brotli 产出逐字节相同的文件。

用法:
    python scripts/fetch_fonts.py [输出目录] [--only 文件名 ...] [--cache-dir 目录] [--verify] [--print-charset]
    # 输出目录默认为脚本同级 ../web/fonts；不给 --only 时重生成全部四个文件
"""
import hashlib
import html
import io
import os
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
import zipfile
from collections import namedtuple
from html.parser import HTMLParser

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
DEFAULT_OUT = os.path.join(ROOT, "web", "fonts")

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")

# ---- 字符集 ----------------------------------------------------------------
# 拉丁（原有）：可打印 ASCII + 法语重音 + 用到的符号（· — …）。Space Grotesk 与 Noto Sans SC 的拉丁部分仍用它。
LATIN = ("".join(chr(c) for c in range(0x20, 0x7F))
         + "ÀÂÄÇÈÉÊËÎÏÔŒÙÛÜàâäçèéêëîïôœùûü"
         + "·—…")
# 法文排版字符（issue #85 的子集范围）：重音字母与连字、法文引号、弯引号、窄不换行空格 / 不换行空格、
# 短横 / 长横、省略号、度、乘号、间隔点、减号。用 \u 写出不可见或易混的几个。
BRIDGE_TYPOGRAPHY = (
    "ÀÂÆÇÉÈÊËÎÏÔŒÙÛÜŸ"
    "àâæçéèêëîïôœùûüÿ"
    "«»\u2018\u2019\u201c\u201d"
    "\u202f\u00a0"
    "\u2013\u2014\u2026\u00b0\u00d7\u00b7\u2212"
)
# Bridge Sans / Bridge Mono 的固定字符表；生成与 check-font-coverage.py 再并上界面文案里提取的字符
BRIDGE_LATIN_FIXED = LATIN + BRIDGE_TYPOGRAPHY

# ---- 上游源文件（本地子集化的三款）-------------------------------------------
# 键 = 源文件名（--cache-dir 里按这个名字找）。url 钉到 release tag / 40 位提交；sha256 不匹配即失败。
# member 非空表示源文件是 zip，取其中这一项并再校验一次 sha256（不解压到磁盘）。
Source = namedtuple("Source", "url sha256 member member_sha256")
SOURCES = {
    # adobe-fonts/source-sans 官方 release 3.052R（tag 对象 5d173ba058bda87bcff2bb2d53b9d2c59d440ff6，
    # 指向提交 ed1808970eb3c7301c9a523bee26473ba0bb62fa；zip 里的 TTF 与该提交 VF/ 目录下的同名文件逐字节相同）
    "VF-source-sans-3.052R.zip": Source(
        "https://github.com/adobe-fonts/source-sans/releases/download/3.052R/VF-source-sans-3.052R.zip",
        "d8e2ac355e06e6a0f0e0a0b1ac0c2451afa707584d7bb9d6b11ef9e4b749904c",
        "VF/SourceSans3VF-Upright.ttf",
        "1147db9a3f0edd4956068de77930148acce2742dd76d57f7239b2b1c687ac63f",
    ),
    # google/fonts 固定提交 bd8f81ddb5c74d5c8897b36ad88b440266245103 的 ofl/dmmono/DMMono-Medium.ttf
    "DMMono-Medium.ttf": Source(
        "https://raw.githubusercontent.com/google/fonts/"
        "bd8f81ddb5c74d5c8897b36ad88b440266245103/ofl/dmmono/DMMono-Medium.ttf",
        "fd327daf461db87b44a87def475d251bf03b997f7c07d9680592d75dbbfaad0b",
        None,
        None,
    ),
    # 同一提交的 ofl/notosanssc/NotoSansSC[wght].ttf（缓存文件名去掉方括号）
    "NotoSansSC-wght.ttf": Source(
        "https://raw.githubusercontent.com/google/fonts/"
        "bd8f81ddb5c74d5c8897b36ad88b440266245103/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf",
        "a3041811a78c361b1de50f953c805e0244951c21c5bd412f7232ef0d899af0da",
        None,
        None,
    ),
}

# ---- 输出表 -------------------------------------------------------------------
# 输出文件名 = 分发名。kind = "google"：spec = (Google 上游家族+字重, 子集字符)；
# kind = "local"：spec = (源文件名, 轴限制 {轴: (最小, 最大)} 或 None, U+202F 指向的码位或 None)。登记在 RENAME 里的
# 用 bridge_latin_charset()、按 RENAME 改 name 表并写 LINE_METRICS；没登记的（Noto Sans SC）用 cjk_charset()、只裁字形。
OUTPUTS = {
    "SpaceGrotesk.woff2": ("google", ("Space Grotesk:wght@600", LATIN)),
    "BridgeSans.woff2":   ("local", ("VF-source-sans-3.052R.zip", {"wght": (400, 700)}, None)),
    "BridgeMono.woff2":   ("local", ("DMMono-Medium.ttf", None, 0x00A0)),
    # 可变字重：CJK 字重跟随元素（小标签 400，立体声/开始传输 600 加粗）。轴不收窄：收窄会把变化量重新取整，
    # 汉字轮廓会挪动零点几个单位；保留 100–900 则各字重的字形与上游逐点相同
    "NotoSansSC.woff2":   ("local", ("NotoSansSC-wght.ttf", None, None)),
}

# ---- 改名 ----------------------------------------------------------------------
# family / style：nameID 1/2/4（非 RIBBI 样式另写 16/17）；ps_prefix：PostScript 名前缀（nameID 6 = 前缀-样式，
# nameID 25 与可变字体命名实例的 PostScript 名同用这个前缀）；upstream：上游族名，署名以外的 name 记录不得再提到它
# （只比字母和数字、忽略大小写，"DM-Mono"、"DM_Mono" 也算提到）；rfn：上游保留字体名，None = 上游无 RFN；
# weight：OS/2 usWeightClass（默认实例的字重）。
Rename = namedtuple("Rename", "family style ps_prefix upstream rfn weight")
RENAME = {
    "BridgeSans.woff2": Rename("Bridge Sans", "Regular", "BridgeSans", "Source Sans", "Source", 400),
    "BridgeMono.woff2": Rename("Bridge Mono", "Medium", "BridgeMono", "DM Mono", None, 500),
}

# ---- 垂直度量 --------------------------------------------------------------------
# line-height: normal 时，行盒高度与基线位置取自首选字体的 ascender / descender / line gap。上一代 Bridge Sans /
# Bridge Mono 子集两款都是 hhea 与 OS/2 typo = 1025 / -275 / 0（单位 1/1000 em）并置 USE_TYPO_METRICS；现用的两款
# 上游各不相同（Source Sans 3 为 1000 / -326 / 0，DM Mono 为 992 / -310 / 0），原样分发的话 7.5–16px 里不少字号的
# 行盒会差 1px、基线跟着挪，中文界面的布局就变了。所以生成时把上一代的值直接写进字体文件（set_line_metrics()），
# 不靠 CSS 的 ascent-/descent-/line-gap-override：较早的 WebKit（macOS 的 WKWebView）不认这三项描述符，写进文件则
# 各引擎按同一组度量排版（Windows DirectWrite 在置了 USE_TYPO_METRICS 时读 OS/2 typo，macOS CoreText 读 hhea）。
LINE_METRICS = (1025, -275, 0)  # (ascender, descender, lineGap)
USE_TYPO_METRICS = 1 << 7       # OS/2 fsSelection bit 7，OS/2 version ≥ 4 才有
# MVAR 里会让各字重的行高 / 裁切区不一样的标签（typo 三项、win 两项）；生成的字体里不许有
MVAR_VERTICAL_TAGS = ("hasc", "hdsc", "hlgp", "hcla", "hcld")

# OFL-1.1 §2 要求「每份拷贝都包含上述版权声明与本许可证」。上游缺 nameID 13 时补上这一句。
OFL_LICENSE_DESC = (
    "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
    "This license is available with a FAQ at https://scripts.sil.org/OFL"
)
# 改名时重写的记录：家族 / 子族 / 唯一 ID / 全名 / PostScript 名 / 排版家族与子族
NAME_IDS_FAMILY = (1, 2, 3, 4, 6, 16, 17)
# 署名记录：0 版权、7 商标、13 许可证声明、14 许可证网址。永不改写，随分发逐字保留；它们本身就会写着上游名字
# （版权行里的 "with Reserved Font Name"、商标声明 "Source is a trademark of Adobe"），不参与残留名字复核。
NAME_IDS_ATTRIBUTION = (0, 7, 13, 14)


# ---- 界面文案提取 ----------------------------------------------------------------
class ExtractError(ValueError):
    """源码结构读不懂（未闭合的字符串 / 注释 / 模板串、未知 script 类型）：宁可报错，也不漏字。"""


_JS_REGEX_PREV = set("(,=:[!&|?{};+-*%~^<>")
_JS_REGEX_WORDS = {"return", "typeof", "instanceof", "in", "of", "new", "delete", "void",
                   "case", "do", "else", "yield", "await", "throw"}
_JS_SIMPLE_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0"}


def _js_unescape(s):
    """还原 JS 字符串转义：\\uXXXX、\\u{...}、\\xXX、\\n 等；转义形式写出的字符同样上屏。"""
    def rep(m):
        e = m.group(1)
        if e.startswith("u{"):
            return chr(int(e[2:-1], 16))
        if e[0] == "u" and len(e) == 5:
            return chr(int(e[1:], 16))
        if e[0] == "x" and len(e) == 3:
            return chr(int(e[1:], 16))
        if e in ("\n", "\r", "\r\n", "\u2028", "\u2029"):  # 行接续
            return ""
        return _JS_SIMPLE_ESCAPES.get(e, e)
    return re.sub(r"\\(u\{[0-9a-fA-F]+\}|u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|\r\n|[\s\S])", rep, s)


def _scan_template(src, i, out):
    """i 指向模板串开头反引号之后；把文字段放进 out，${...} 里的代码递归扫描。返回闭合反引号之后的位置。"""
    n, start = len(src), i
    while i < n:
        c = src[i]
        if c == "\\":
            i += 2
            continue
        if c == "`":
            out.append(_js_unescape(src[start:i]))
            return i + 1
        if c == "$" and src.startswith("{", i + 1):
            out.append(_js_unescape(src[start:i]))
            i = _scan_js(src, i + 2, out, True)
            start = i
            continue
        i += 1
    raise ExtractError("未闭合的模板字符串")


def _scan_js(src, i, out, in_expr):
    """扫描 JS 代码，把字符串字面量（解码后）放进 out。注释与正则字面量跳过。
    in_expr=True 表示在模板串的 ${...} 里，遇到配对的 } 返回其后位置。"""
    n = len(src)
    prev, word, ident, depth = "", "", False, 0
    while i < n:
        c = src[i]
        d = src[i + 1] if i + 1 < n else ""
        if c == "/" and d == "/":
            e = src.find("\n", i)
            i = n if e < 0 else e
            continue
        if c == "/" and d == "*":
            e = src.find("*/", i + 2)
            if e < 0:
                raise ExtractError("未闭合的 /* 注释")
            i = e + 2
            continue
        if c in "'\"":
            j = i + 1
            while True:
                if j >= n or src[j] in "\r\n":
                    raise ExtractError("未闭合的字符串（第 %d 行）" % (src.count("\n", 0, i) + 1))
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == c:
                    break
                j += 1
            out.append(_js_unescape(src[i + 1:j]))
            i, prev, word, ident = j + 1, "a", "", False
            continue
        if c == "`":
            i = _scan_template(src, i + 1, out)
            prev, word, ident = "a", "", False
            continue
        if c == "/" and (prev == "" or prev in _JS_REGEX_PREV or (word in _JS_REGEX_WORDS and prev.isalpha())):
            j, in_class = i + 1, False
            while True:
                if j >= n or src[j] in "\r\n":
                    raise ExtractError("未闭合的正则字面量（第 %d 行）" % (src.count("\n", 0, i) + 1))
                ch = src[j]
                if ch == "\\":
                    j += 2
                    continue
                if ch == "[":
                    in_class = True
                elif ch == "]":
                    in_class = False
                elif ch == "/" and not in_class:
                    break
                j += 1
            j += 1
            while j < n and (src[j].isalnum() or src[j] in "_$"):  # flags
                j += 1
            i, prev, word, ident = j, "a", "", False
            continue
        if in_expr:
            if c == "{":
                depth += 1
            elif c == "}":
                if depth == 0:
                    return i + 1
                depth -= 1
        if c.isalnum() or c in "_$":
            word = word + c if ident else c
            ident = True
            prev = c
        elif c.isspace():
            ident = False
        else:
            ident, word, prev = False, "", c
        i += 1
    if in_expr:
        raise ExtractError("未闭合的模板表达式 ${...}")
    return i


def js_strings(src):
    """JS 源码里全部字符串字面量（含模板串的文字段）解码后的内容；注释与正则字面量不算。
    字符串里若写了 HTML 实体（经 innerHTML 上屏时会被解码），解码后的字符一并算进来。"""
    out = []
    _scan_js(src, 0, out, False)
    return out + [html.unescape(s) for s in out if "&" in s]


def css_strings(src):
    """CSS 里的全部字符串（content: "…" 等），去掉注释，还原 \\hex 转义。"""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c == "/" and src.startswith("*", i + 1):
            e = src.find("*/", i + 2)
            if e < 0:
                raise ExtractError("CSS 里未闭合的 /* 注释")
            i = e + 2
            continue
        if c in "'\"":
            j = i + 1
            while True:
                if j >= n:
                    raise ExtractError("CSS 里未闭合的字符串")
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == c:
                    break
                j += 1
            raw = src[i + 1:j]
            out.append(re.sub(r"\\([0-9a-fA-F]{1,6})\s?|\\([\s\S])",
                              lambda m: chr(int(m.group(1), 16)) if m.group(1) else
                              ("" if m.group(2) == "\n" else m.group(2)), raw))
            i = j + 1
            continue
        i += 1
    return out


_JS_SCRIPT_TYPES = {"", "module", "text/javascript", "application/javascript"}


class _VisibleHtml(HTMLParser):
    """HTML 的可见文本：文本节点 + 用页面字体上屏的属性；<script> 交给 JS 扫描，<style> 交给 CSS 扫描，
    注释与 <title> 丢弃。title 提示框与 aria-* 由系统界面 / 读屏器呈现，不经 @font-face，不算。"""

    VISIBLE_ATTRS = {"placeholder", "alt", "label", "value"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.texts, self.scripts, self.styles = [], [], []
        self._raw, self._buf = None, []

    def _attrs(self, attrs):
        for k, v in attrs:
            if v and k in self.VISIBLE_ATTRS:
                self.texts.append(v)

    def handle_starttag(self, tag, attrs):
        self._attrs(attrs)
        if tag == "script":
            stype = (dict(attrs).get("type") or "").strip().lower()
            if stype not in _JS_SCRIPT_TYPES:
                raise ExtractError("不认识的 <script type=%r>：请在 fetch_fonts.py 里明确它算不算界面文案" % stype)
            self._raw, self._buf = "script", []
        elif tag in ("style", "title"):
            self._raw, self._buf = tag, []

    def handle_startendtag(self, tag, attrs):
        self._attrs(attrs)

    def handle_endtag(self, tag):
        if self._raw and tag == self._raw:
            if tag != "title":
                (self.scripts if tag == "script" else self.styles).append("".join(self._buf))
            self._raw, self._buf = None, []

    def handle_data(self, data):
        if self._raw:
            self._buf.append(data)
        else:
            self.texts.append(data)


def html_strings(src):
    p = _VisibleHtml()
    p.feed(src)
    p.close()
    if p._raw:
        raise ExtractError("未闭合的 <%s>" % p._raw)
    out = list(p.texts)
    for s in p.scripts:
        out += js_strings(s)
    for s in p.styles:
        out += css_strings(s)
    return out


# web/ 下不属于界面文案的目录：JUCE 官方 JS helper、字体本身
UI_SKIP_DIRS = ("web/js/juce", "web/fonts")


def ui_sources(root=ROOT):
    """web/ 下参与文案提取的文件（相对仓库根，/ 分隔，排序稳定）。"""
    web = os.path.join(root, "web")
    found = []
    for dirpath, dirs, files in os.walk(web):
        rel = os.path.relpath(dirpath, root).replace("\\", "/")
        dirs[:] = sorted(d for d in dirs if "%s/%s" % (rel, d) not in UI_SKIP_DIRS)
        for fn in sorted(files):
            if fn.endswith((".js", ".mjs", ".html", ".css")):
                found.append("%s/%s" % (rel, fn))
    return found


def ui_chars(root=ROOT):
    """{字符: {来源文件, ...}}：界面文案（html 文本节点与上屏属性、js 字符串、css 字符串）里出现的全部字符。"""
    chars = {}
    for rel in ui_sources(root):
        with open(os.path.join(root, rel), "r", encoding="utf-8") as f:
            src = f.read()
        try:
            if rel.endswith((".js", ".mjs")):
                strings = js_strings(src)
            elif rel.endswith(".html"):
                strings = html_strings(src)
            else:
                strings = css_strings(src)
        except ExtractError as exc:
            raise ExtractError("%s：%s" % (rel, exc))
        for s in strings:
            for c in s:
                chars.setdefault(c, set()).add(rel)
    return chars


def usable(c):
    """能进字符集的字符：排除控制符、代理项、私用区和未分配码位。"""
    return unicodedata.category(c) not in ("Cc", "Cs", "Co", "Cn")


def is_cjk(c):
    """只能由 Noto Sans SC 提供字形的字符：部首、中日韩符号与标点、假名、注音、统一表意文字、谚文、
    兼容表意文字、竖排与小写变体、全角形式、扩展 B 以上。不算进拉丁字体的要求。"""
    o = ord(c)
    return (0x2E80 <= o <= 0x9FFF or 0xAC00 <= o <= 0xD7AF or 0xF900 <= o <= 0xFAFF
            or 0xFE10 <= o <= 0xFE1F or 0xFE30 <= o <= 0xFE6F or 0xFF00 <= o <= 0xFFEF
            or 0x20000 <= o <= 0x3FFFF)


def bridge_latin_charset(root=ROOT, chars=None):
    """Bridge Sans / Bridge Mono 必须覆盖的字符：固定字符表 ∪ 界面文案里的全部非汉字字符。"""
    chars = ui_chars(root) if chars is None else chars
    return set(BRIDGE_LATIN_FIXED) | {c for c in chars if usable(c) and not is_cjk(c)}


def cjk_charset(root=ROOT, chars=None):
    """Noto Sans SC 必须覆盖的字符：LATIN ∪ 界面文案里的全部汉字与全角标点。"""
    chars = ui_chars(root) if chars is None else chars
    return set(LATIN) | {c for c in chars if usable(c) and is_cjk(c)}


def local_charset(fname, root=ROOT, chars=None):
    """本地子集化的文件各自的字符集：改名的拉丁两款与 Noto Sans SC 不同。"""
    return (bridge_latin_charset if fname in RENAME else cjk_charset)(root, chars)


# ---- 取源文件 ------------------------------------------------------------------
def sha256(data):
    return hashlib.sha256(data).hexdigest()


def fetch(url, ua=UA, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def load_source(name, cache_dir, sources=None):
    """返回校验过的字体字节。cache_dir 里有同名文件就用它（照样校验，不符即失败，不会悄悄改下载），
    没有就下载、校验后存进 cache_dir；不给 cache_dir 时只下载不落盘。"""
    src = (sources or SOURCES)[name]
    cached = os.path.join(cache_dir, name) if cache_dir else None
    if cached and os.path.isfile(cached):
        with open(cached, "rb") as f:
            data = f.read()
        where = "缓存 " + cached
    else:
        print("   下载 %s" % src.url)
        data = fetch(src.url, ua="synchain-bridge-fetch-fonts", timeout=300)
        where = src.url
    got = sha256(data)
    if got != src.sha256:
        raise SystemExit("!! %s 的 sha256 是 %s，钉死的是 %s（来源：%s）；与固定版本不一致，拒绝使用"
                         % (name, got, src.sha256, where))
    if cached and not os.path.isfile(cached):
        os.makedirs(cache_dir, exist_ok=True)
        with open(cached, "wb") as f:
            f.write(data)
    if not src.member:
        return data
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if src.member not in z.namelist():
            raise SystemExit("!! %s 里没有 %s" % (name, src.member))
        member = z.read(src.member)
    got = sha256(member)
    if got != src.member_sha256:
        raise SystemExit("!! %s 里 %s 的 sha256 是 %s，钉死的是 %s；拒绝使用"
                         % (name, src.member, got, src.member_sha256))
    return member


# ---- 子集化、收窄轴、改名、复核 ------------------------------------------------------
def _squash(text):
    """只留字母和数字、忽略大小写的比较形式："SourceSans3VF-Regular" 里能找到 "Source Sans"，
    "DM-Mono-Medium"、"DM_Mono" 里也能找到 "DM Mono"。"""
    return re.sub(r"[\W_]+", "", text.casefold())


def _mentions(value, needle):
    return bool(needle) and _squash(needle) in _squash(value)


def _attribution(font):
    return {(r.nameID, r.platformID, r.platEncID, r.langID): r.toUnicode()
            for r in font["name"].names if r.nameID in NAME_IDS_ATTRIBUTION}


def referenced_name_ids(font):
    """fvar / STAT 引用的 nameID（轴名、命名实例的子族名与 PostScript 名、STAT 轴值名与省略回退名）。"""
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
        if st.DesignAxisRecord:
            for a in st.DesignAxisRecord.Axis:
                ids.add(a.AxisNameID)
        if st.AxisValueArray:
            for v in st.AxisValueArray.AxisValue:
                ids.add(v.ValueNameID)
    return ids


def _unique_id(version_record, ps_name):
    """nameID 3 惯例是 "<版本>;<厂商>;<PostScript 名>"。版本取自 nameID 5（"Version 3.052;..."），厂商段改成本仓。"""
    m = re.search(r"Version\s+([0-9][0-9.]*)", version_record or "")
    return ";".join(p for p in (m.group(1) if m else "", "Synchain", ps_name) if p)


# OS/2 fsSelection 的 ITALIC(0) / BOLD(5) / REGULAR(6) 位，head.macStyle 的 Bold(0) / Italic(1) 位
FS_STYLE_MASK = 0x61
MAC_STYLE_MASK = 0x03


def style_bits(spec):
    """按子族名（RIBBI 样式取 style，其余样式的 nameID 2 是 Regular）算 (fsSelection 样式位, macStyle 样式位)。"""
    sub = spec.style if spec.style in ("Regular", "Bold", "Italic", "Bold Italic") else "Regular"
    bold, italic = "Bold" in sub, "Italic" in sub
    sel = (0x20 if bold else 0) | (0x01 if italic else 0) | (0 if bold or italic else 0x40)
    return sel, (0x01 if bold else 0) | (0x02 if italic else 0)


def rename_font(font, spec):
    """按 RENAME 登记重写 name 表（OFL-1.1 §3），署名记录（NAME_IDS_ATTRIBUTION）一字不动，缺 13 就补。

    - 家族 / 子族 / 唯一 ID / 全名 / PostScript 名（1/2/3/4/6，非 RIBBI 样式另写 16/17）写成登记名；
    - 已有的 18（Mac 兼容全名）、21/22（WWS 家族 / 子族）、25（可变字体 PostScript 名前缀）同步改写；
    - 可变字体命名实例的 PostScript 名改写为 "<前缀>-<实例子族名>"（实例保留，fvar 引用不悬空）；
    - 其余仍提到上游族名或保留字体名、又没有被 fvar/STAT 引用的记录删掉；被引用却改不掉的，由 verify_font 判红。
    """
    name = font["name"]
    ribbi = spec.style in ("Regular", "Bold", "Italic", "Bold Italic")
    full = "%s %s" % (spec.family, spec.style)
    ps_name = "%s-%s" % (spec.ps_prefix, spec.style.replace(" ", ""))
    for slot in sorted({(r.platformID, r.platEncID, r.langID) for r in name.names if r.nameID == 1}):
        version = name.getName(5, *slot)
        values = {
            1: spec.family if ribbi else full,
            2: spec.style if ribbi else "Regular",
            3: _unique_id(version.toUnicode() if version else "", ps_name),
            4: full,
            6: ps_name,
            16: spec.family,
            17: spec.style,
        }
        for nid in NAME_IDS_FAMILY:
            if nid in (16, 17) and ribbi and name.getName(nid, *slot) is None:
                continue  # RIBBI 样式不需要排版家族 / 子族
            name.setName(values[nid], nid, *slot)
        for nid, value in ((18, full), (21, spec.family), (22, spec.style), (25, spec.ps_prefix)):
            if name.getName(nid, *slot) is not None:
                name.setName(value, nid, *slot)
        if name.getName(13, *slot) is None:
            name.setName(OFL_LICENSE_DESC, 13, *slot)
    if "fvar" in font:
        for inst in font["fvar"].instances:
            if inst.postscriptNameID in (None, 0xFFFF):
                continue
            sub = name.getDebugName(inst.subfamilyNameID) or ""
            value = "%s-%s" % (spec.ps_prefix, re.sub(r"[^A-Za-z0-9]", "", sub))
            for r in [r for r in name.names if r.nameID == inst.postscriptNameID]:
                name.setName(value, r.nameID, r.platformID, r.platEncID, r.langID)
    font["OS/2"].usWeightClass = spec.weight
    # OS/2 fsSelection 与 head.macStyle 的 REGULAR / BOLD / ITALIC 位跟着子族名（nameID 2）走：Source Sans 3 上游
    # 的默认实例是 ExtraLight 200，这几位一位都没置；默认实例改成 400 Regular 后补上 REGULAR。其余位不动。
    sel, mac = style_bits(spec)
    font["OS/2"].fsSelection = (font["OS/2"].fsSelection & ~FS_STYLE_MASK) | sel
    font["head"].macStyle = (font["head"].macStyle & ~MAC_STYLE_MASK) | mac
    keep = set(NAME_IDS_ATTRIBUTION) | set(NAME_IDS_FAMILY) | referenced_name_ids(font)
    dropped = sorted({(r.nameID, r.toUnicode()) for r in name.names
                      if r.nameID not in keep
                      and (_mentions(r.toUnicode(), spec.upstream) or _mentions(r.toUnicode(), spec.rfn))})
    for nid, value in dropped:
        print("   删除仍提到上游名字的 name 记录 %d：%r" % (nid, value))
    drop_ids = {nid for nid, _ in dropped}
    name.names = [r for r in name.names if r.nameID not in drop_ids]


def alias_nnbsp(font, target):
    """字体没有 U+202F 时，让它指向 target 码位的字形（DM Mono：U+00A0）。字体自己有就不动。"""
    best = font.getBestCmap()
    if 0x202F in best:
        return
    glyph = best.get(target)
    if glyph is None:
        raise SystemExit("!! 子集里没有 U+%04X，无法给 U+202F 指字形" % target)
    for t in font["cmap"].tables:
        if t.isUnicode():
            t.cmap[0x202F] = glyph


def vertical_metric_tags(font):
    """MVAR 里会改变纵向度量（MVAR_VERTICAL_TAGS）的标签，排序后返回；没有 MVAR 时为空。"""
    if "MVAR" not in font:
        return []
    return sorted({r.ValueTag for r in font["MVAR"].table.ValueRecord} & set(MVAR_VERTICAL_TAGS))


def set_line_metrics(font, metrics=LINE_METRICS):
    """把 hhea 与 OS/2 typo 的 ascender / descender / lineGap 写成 metrics（上一代子集的值，见 LINE_METRICS），
    置 OS/2 fsSelection 的 USE_TYPO_METRICS。usWinAscent / usWinDescent 只放大不缩小（不小于新的 ascender /
    descender，也不小于上游原值），按 win 裁切字形的渲染器（GDI）不会因此裁掉字形。
    MVAR 若带纵向度量的变化量（各字重行高会不同）就失败，不悄悄删掉。"""
    asc, desc, gap = metrics
    os2, hhea = font["OS/2"], font["hhea"]
    if os2.version < 4:
        raise SystemExit("!! OS/2 version 是 %d，低于 4 没有 USE_TYPO_METRICS 位" % os2.version)
    tags = vertical_metric_tags(font)
    if tags:
        raise SystemExit("!! MVAR 里有纵向度量的变化量 %s，各字重的行高会不一样；先想清楚再改生成脚本" % tags)
    hhea.ascent, hhea.descent, hhea.lineGap = asc, desc, gap
    os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = asc, desc, gap
    os2.fsSelection |= USE_TYPO_METRICS
    os2.usWinAscent = max(os2.usWinAscent, asc)
    os2.usWinDescent = max(os2.usWinDescent, -desc)


def line_metric_problems(font, metrics=LINE_METRICS):
    """set_line_metrics() 的复核；返回问题列表（空 = 通过）。"""
    asc, desc, _gap = metrics
    hhea, os2 = font["hhea"], font["OS/2"]
    problems = []
    got = (hhea.ascent, hhea.descent, hhea.lineGap)
    if got != tuple(metrics):
        problems.append("hhea ascender / descender / lineGap 应为 %s，实际 %s" % (tuple(metrics), got))
    got = (os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap)
    if got != tuple(metrics):
        problems.append("OS/2 sTypoAscender / sTypoDescender / sTypoLineGap 应为 %s，实际 %s" % (tuple(metrics), got))
    if os2.version < 4 or not os2.fsSelection & USE_TYPO_METRICS:
        problems.append("OS/2 fsSelection 没置 USE_TYPO_METRICS（version %d，fsSelection 0x%04X）"
                        % (os2.version, os2.fsSelection))
    if os2.usWinAscent < asc or os2.usWinDescent < -desc:
        problems.append("OS/2 usWinAscent / usWinDescent 应不小于 %d / %d，实际 %d / %d"
                        % (asc, -desc, os2.usWinAscent, os2.usWinDescent))
    tags = vertical_metric_tags(font)
    if tags:
        problems.append("MVAR 里有纵向度量的变化量 %s" % tags)
    return problems


def verify_font(font, spec, attribution_before, charset, axes):
    """生成后的 fail-closed 复核；返回问题列表（空 = 通过）。"""
    problems = []
    name = font["name"]
    for r in name.names:
        if r.nameID in NAME_IDS_ATTRIBUTION:
            continue
        value = r.toUnicode()
        if spec.rfn and spec.rfn.casefold() in value.casefold():
            problems.append("nameID %d 含保留字体名 %r：%r" % (r.nameID, spec.rfn, value))
        if _mentions(value, spec.upstream):
            problems.append("nameID %d 残留上游族名 %r：%r" % (r.nameID, spec.upstream, value))
    after = _attribution(font)
    for key, value in attribution_before.items():
        if after.get(key) != value:
            problems.append("署名记录 nameID %d（平台 %d/%d 语言 0x%04X）被改动或丢失" % key)
    for nid in (0, 13, 14):
        if not any(r.nameID == nid and r.toUnicode().strip() for r in name.names):
            problems.append("缺 nameID %d（OFL-1.1 §2 要求随分发保留版权与许可证）" % nid)
    present = {r.nameID for r in name.names}
    dangling = sorted(referenced_name_ids(font) - present)
    if dangling:
        problems.append("fvar/STAT 引用的 nameID %s 不存在" % dangling)
    cmap = font.getBestCmap()
    missing = sorted(c for c in charset if ord(c) not in cmap)
    if missing:
        problems.append("缺字 %s" % " ".join("U+%04X" % ord(c) for c in missing))
    if axes:
        got = {a.axisTag: (a.minValue, a.defaultValue, a.maxValue) for a in font["fvar"].axes} if "fvar" in font else {}
        for tag, (lo, hi) in axes.items():
            if tag not in got or (got[tag][0], got[tag][2]) != (lo, hi) or not lo <= got[tag][1] <= hi:
                problems.append("轴 %s 应收窄到 %s–%s，实际 %r" % (tag, lo, hi, got.get(tag)))
    elif "fvar" in font:
        problems.append("静态字体不应带 fvar")
    if font["OS/2"].usWeightClass != spec.weight:
        problems.append("usWeightClass 应为 %d，实际 %d" % (spec.weight, font["OS/2"].usWeightClass))
    sel, mac = style_bits(spec)
    if (font["OS/2"].fsSelection & FS_STYLE_MASK, font["head"].macStyle & MAC_STYLE_MASK) != (sel, mac):
        problems.append("fsSelection / macStyle 的样式位应为 0x%02X / 0x%X，实际 0x%02X / 0x%X" % (
            sel, mac, font["OS/2"].fsSelection & FS_STYLE_MASK, font["head"].macStyle & MAC_STYLE_MASK))
    problems += line_metric_problems(font)
    return problems


def _upstream_layout(font):
    """只裁字形的字体不许变的排版数据：可变轴范围、hhea / OS/2 typo / win 垂直度量、fsSelection、字重、每 em 单位数。"""
    hhea, os2 = font["hhea"], font["OS/2"]
    return {
        "可变轴": [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in font["fvar"].axes] if "fvar" in font else [],
        "hhea 度量": (hhea.ascent, hhea.descent, hhea.lineGap),
        "OS/2 typo 度量": (os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap),
        "OS/2 win 度量": (os2.usWinAscent, os2.usWinDescent),
        "fsSelection": os2.fsSelection,
        "usWeightClass": os2.usWeightClass,
        "unitsPerEm": font["head"].unitsPerEm,
    }


# 不改名的本地子集：文件 -> 上游保留字体名（署名以外的 name 记录不得含它）
PLAIN_RFN = {"NotoSansSC.woff2": "Source"}


def verify_plain_font(font, rfn, attribution_before, layout_before, charset):
    """不改名、只裁字形的字体的 fail-closed 复核；返回问题列表（空 = 通过）。"""
    problems = ["nameID %d 含保留字体名 %r：%r" % (r.nameID, rfn, r.toUnicode()) for r in font["name"].names
                if r.nameID not in NAME_IDS_ATTRIBUTION and rfn and rfn.casefold() in r.toUnicode().casefold()]
    if _attribution(font) != attribution_before:
        problems.append("署名记录（nameID 0 / 7 / 13 / 14）与上游不一致")
    ids = {r.nameID for r in font["name"].names}
    for nid in (0, 13, 14):
        if nid not in ids:
            problems.append("缺 nameID %d（OFL-1.1 §2 要求随分发保留版权与许可证）" % nid)
    dangling = sorted(referenced_name_ids(font) - ids)
    if dangling:
        problems.append("fvar/STAT 引用的 nameID %s 不存在" % dangling)
    after = _upstream_layout(font)
    problems += ["%s 应与上游相同 %r，实际 %r" % (k, v, after[k]) for k, v in layout_before.items() if after[k] != v]
    cmap = font.getBestCmap()
    missing = sorted(c for c in charset if ord(c) not in cmap)
    if missing:
        problems.append("缺字 %s" % " ".join("U+%04X" % ord(c) for c in missing))
    return problems


def build_local(fname, data, charset):
    """把校验过的源字体子集化 → 收窄轴 → 写垂直度量 → 改名 → 指 U+202F → 复核，返回 woff2 字节。
    没登记在 RENAME 里的（Noto Sans SC）只子集化再复核。复核不过即退出，不产出。"""
    from fontTools import subset
    from fontTools.varLib import instancer

    _kind, (_src, axes, nnbsp) = OUTPUTS[fname]
    spec = RENAME.get(fname)
    opts = subset.Options()
    # layout_features 用 fontTools 默认表：浏览器默认开启的特性（kern / liga / calt / ccmp / locl / mark / mkmk /
    # rvrn 等）全在里面；子集里用不到的查找表随字形一起裁掉
    opts.name_IDs = ["*"]          # nameID < 256 全留（含 0/7/8/9/11/12/13/14 署名与厂商信息），≥ 256 只留被引用的
    opts.name_legacy = True
    opts.name_languages = ["*"]
    opts.notdef_outline = True     # 缺字画方框而不是空白：方块看得见
    opts.glyph_names = False
    font = subset.load_font(io.BytesIO(data), opts)   # 不重算时间戳：同样的输入产出同样的字节
    before, layout = _attribution(font), _upstream_layout(font)
    sub = subset.Subsetter(options=opts)
    sub.populate(text="".join(sorted(charset)))
    sub.subset(font)
    if spec is None:
        if fname not in PLAIN_RFN:
            raise SystemExit("!! %s 是本地子集，但 RENAME 和 PLAIN_RFN 都没登记它（改名分发登记前者，只裁字形登记后者）" % fname)
        problems = verify_plain_font(font, PLAIN_RFN[fname], before, layout, charset)
    else:
        if axes:
            font = instancer.instantiateVariableFont(font, {k: tuple(v) for k, v in axes.items()})
        set_line_metrics(font)   # 收窄轴之后写：instancer 会按新默认实例重算 MVAR 管到的字段
        rename_font(font, spec)
        if nnbsp is not None:
            alias_nnbsp(font, nnbsp)
        problems = verify_font(font, spec, before, charset, axes)
    if problems:
        raise SystemExit("!! %s 复核不通过，不写盘：\n   %s" % (fname, "\n   ".join(problems)))
    font.flavor = "woff2"
    buf = io.BytesIO()
    font.save(buf)
    return buf.getvalue()


def build_google(fname):
    family, text = OUTPUTS[fname][1]
    q = {"family": family, "display": "swap", "text": text}
    url = "https://fonts.googleapis.com/css2?" + urllib.parse.urlencode(q, quote_via=urllib.parse.quote)
    css = fetch(url).decode("utf-8")
    m = re.search(r"src:\s*url\((https://[^)]+)\)", css)
    if not m:
        print(css[:800])
        raise SystemExit("!! CSS 里没找到 woff2 url: %s" % family)
    return fetch(m.group(1))


USAGE = """用法：python scripts/fetch_fonts.py [输出目录] [--only 文件名 ...] [--cache-dir 目录] [--verify] [--print-charset]
  输出目录          默认 <仓库根>/web/fonts。
  --only 文件名 ... 只重生成这些文件（%s）；不给时全部重生成。
  --cache-dir 目录  本地子集化三款的源文件缓存：目录里有同名文件就用它（仍校验 sha256，不符即失败），
                    没有就下载、校验后存进去。文件名见 SOURCES：%s。
  --verify          重新生成但不写盘，与输出目录里的现有文件逐字节比较，不同即非零退出。
  --print-charset   只打印各款本地子集的字符集与来源，不联网、不写文件。
  --help, -h        打印本说明。""" % (" ".join(OUTPUTS), " ".join(SOURCES))


def parse_args(argv):
    args = {"out": None, "only": None, "cache_dir": None, "verify": False, "print_charset": False}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--help", "-h"):
            print(USAGE)
            raise SystemExit(0)
        if a == "--only":
            names = []
            while i + 1 < len(argv) and not argv[i + 1].startswith("--"):
                i += 1
                names.append(argv[i])
            if not names:
                raise SystemExit("!! --only 后面要跟文件名\n" + USAGE)
            unknown = [n for n in names if n not in OUTPUTS]
            if unknown:
                raise SystemExit("!! --only 里有不认识的文件 %s（可选：%s）" % (unknown, " ".join(OUTPUTS)))
            args["only"] = names
        elif a == "--cache-dir":
            i += 1
            if i >= len(argv):
                raise SystemExit("!! --cache-dir 需要一个目录\n" + USAGE)
            args["cache_dir"] = argv[i]
        elif a == "--verify":
            args["verify"] = True
        elif a == "--print-charset":
            args["print_charset"] = True
        elif a.startswith("-"):
            raise SystemExit("!! 无法识别的参数 %s\n%s" % (a, USAGE))
        elif args["out"] is None:
            args["out"] = a
        else:
            raise SystemExit("!! 只接受一个位置参数（输出目录）\n" + USAGE)
        i += 1
    return args


def print_charset():
    chars = ui_chars()
    latin = bridge_latin_charset(chars=chars)
    extra = sorted(c for c in latin if c not in BRIDGE_LATIN_FIXED)
    print("参与提取的文件：%s" % ", ".join(ui_sources()))
    print("Bridge Sans / Bridge Mono 字符集 %d 个（固定字符表 %d，界面文案另加 %d）"
          % (len(latin), len(set(BRIDGE_LATIN_FIXED)), len(extra)))
    for c in extra:
        print("   U+%04X %r  来自 %s" % (ord(c), c, ", ".join(sorted(chars[c]))))
    print("".join(sorted(latin)))
    cjk = cjk_charset(chars=chars) - set(LATIN)
    print("Noto Sans SC 字符集：LATIN %d 个，界面文案里的汉字与全角标点 %d 个" % (len(set(LATIN)), len(cjk)))
    print("".join(sorted(cjk)))


def main(argv):
    args = parse_args(argv)
    if args["print_charset"]:
        print_charset()
        return 0
    out = os.path.abspath(args["out"] or DEFAULT_OUT)
    targets = args["only"] or list(OUTPUTS)
    chars = ui_chars() if any(OUTPUTS[t][0] == "local" for t in targets) else None
    if not args["verify"]:
        os.makedirs(out, exist_ok=True)
    differ = []
    for fname in targets:
        kind, spec = OUTPUTS[fname]
        if kind == "local":
            data = build_local(fname, load_source(spec[0], args["cache_dir"]), local_charset(fname, chars=chars))
            note = ("  (name 表已改名为 %r，复核通过)" % RENAME[fname].family if fname in RENAME
                    else "  (只裁字形、不改名，复核通过)")
        else:
            data = build_google(fname)
            note = ""
        path = os.path.join(out, fname)
        if args["verify"]:
            old = open(path, "rb").read() if os.path.isfile(path) else b""
            same = old == data
            if not same:
                differ.append(fname)
            print("%s %-20s %6d bytes  sha256 %s%s" % ("SAME" if same else "DIFF", fname, len(data), sha256(data), note))
            continue
        with open(path, "wb") as f:
            f.write(data)
        print("OK %-20s %6d bytes  sha256 %s%s" % (fname, len(data), sha256(data), note))
    if differ:
        print("!! 与 %s 里的现有文件不同：%s" % (out, ", ".join(differ)))
        return 1
    print("-> ", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
