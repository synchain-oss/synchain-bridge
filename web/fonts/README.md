# web/fonts — 离线子集字体

插件 WebView UI 用的字体，**离线打包**进插件（DAW 联网敏感，绝不运行期拉 Google Fonts / CDN）。
每个 `.woff2` 都是子集：只含 UI 用到的字形，四款合计 76,808 字节（约 75 KiB）。
四款都是 SIL Open Font License 1.1，来源、哈希、版权行与改名依据见 [`THIRD-PARTY-NOTICES.md`](../../THIRD-PARTY-NOTICES.md)。

| 文件 | @font-face family | 来源（上游） | 内嵌字重 | 码位 / 字形 | 字节 | 用途（styles.css 变量） |
|---|---|---|---|---|---|---|
| `SpaceGrotesk.woff2` | `Space Grotesk` | Space Grotesk（Google Fonts `text=` 子集） | 600 | 220 / 286 | 12,252 | `--ff-grotesk`：品牌名、大数字 |
| `BridgeSans.woff2` | `Bridge Sans` | Source Sans 3 3.052（官方 release 3.052R 的可变字体，本地子集化，改名分发，见下） | 400–700（可变） | 144 / 197 | 18,852 | `--ff-sans`：词语和句子——正文、标签、小标、状态词、按钮、说明、标题 |
| `BridgeMono.woff2` | `Bridge Mono` | DM Mono 1.000 Medium（google/fonts 固定提交，本地子集化，改名分发，见下） | 500 | 144 / 161 | 11,420 | `--ff-mono`：数值和紧跟它的单位——dBFS / ms / kHz 读数、百分比、端口、刻度、版本号 |
| `NotoSansSC.woff2` | `Noto Sans SC` | Noto Sans SC 2.004（google/fonts 固定提交的可变字体，本地子集化，只裁字形、不改名） | 可变（文件内 wght 轴 100–900） | 195 / 224 | 34,284 | 界面用到的全部汉字与全角标点（经三条字体栈的 fallback 命中）；字重跟随元素 |

「码位」是 cmap 里的码位数，「字形」含 `.notdef` 与连字等不直接映射码位的字形；字节数是当前分发文件的大小，
重新生成后在同一个改动里更新这张表。上一版 Bridge Sans / Bridge Mono 子集（19,576 / 11,496 字节）的上游家族已整体换掉，
仓内不再内嵌。

## 字符集

`BridgeSans.woff2` 与 `BridgeMono.woff2` 用同一份字符集（`scripts/fetch_fonts.py` 的 `bridge_latin_charset()`）：

1. 原有拉丁字符表 `LATIN`：可打印 ASCII + 法语重音 + `· — …`；
2. 法文排版字符 `BRIDGE_TYPOGRAPHY`：`À Â Æ Ç É È Ê Ë Î Ï Ô Œ Ù Û Ü Ÿ` 及小写、`« » ‘ ’ “ ”`、
   U+202F（窄不换行空格）、U+00A0（不换行空格）、`– — … ° × · −`（U+2212 减号）；
3. 界面文案里出现的全部非汉字字符：从 `web/`（不含 `web/js/juce/` 与本目录）的 html 文本节点与
   `placeholder` / `alt` / `value` / `label` 属性、js 字符串字面量（含模板串，`\u` 转义照样还原）、css 字符串里提取；
   注释、正则字面量、`<title>`、`title` 提示框与 `aria-*` 不算（它们不经页面字体上屏）。

当前三者合计 144 个字符，第 3 项没有超出前两项的字符。DM Mono 上游没有 U+202F，生成时让它指向 U+00A0 的字形
（等宽字体里两者都是 0.6 em）；Source Sans 3 自带 U+202F。

`SpaceGrotesk.woff2` 子集是 `LATIN`；`NotoSansSC.woff2` 子集是 `LATIN` 加界面文案里出现的全部汉字与全角标点
（`cjk_charset()`，提取规则同上第 3 项，当前 66 个汉字加全角问号）。改了中文词条就要重新生成它，
漏掉的字会回退到宿主系统的中文字体，各平台长得不一样；`scripts/check-font-coverage.py` 缺一个字就判红。

## 为什么叫 `Bridge Sans` / `Bridge Mono`

这两个文件是上游 Source Sans 3 / DM Mono 的子集。按 OFL-1.1：

- **子集化 = 修改**：产物是许可证意义上的 *Modified Version*。
- **§3 保留字体名（Reserved Font Name）**：Source Sans 3 的保留字体名是 **`Source`**，Modified Version **不得**
  在名字里使用它。§3 明确「This restriction only applies to the primary font name as presented to the users」——
  受限的是**呈现给用户的主字体名**，也就是字体 `name` 表里的家族名 / 全名 / PostScript 名，**不只是文件名和
  CSS family**。DM Mono 没有保留字体名，改名不是许可要求，是为了让 CSS 族名不随上游字体变；既然改了，
  就改干净。两层都换成 Bridge 名字：
  - 外层：文件名 `BridgeSans.woff2` / `BridgeMono.woff2`，`@font-face` family `Bridge Sans` / `Bridge Mono`；
  - 二进制内：`scripts/fetch_fonts.py` 的 `rename_font()` 用 fontTools 重写 `name` 表——
    Bridge Sans 的 nameID 1 / 2 / 3 / 4 / 6 = `Bridge Sans` / `Regular` / `3.052;Synchain;BridgeSans-Regular` /
    `Bridge Sans Regular` / `BridgeSans-Regular`，nameID 25（可变字体 PostScript 名前缀）= `BridgeSans`，
    四个命名实例的 PostScript 名 = `BridgeSans-Regular` / `-Medium` / `-Semibold` / `-Bold`；
    Bridge Mono 的 nameID 1 / 2 / 3 / 4 / 6 / 16 / 17 = `Bridge Mono Medium` / `Regular` /
    `1.000;Synchain;BridgeMono-Medium` / `Bridge Mono Medium` / `BridgeMono-Medium` / `Bridge Mono` / `Medium`。
    署名以外的每一条 `name` 记录（含 fvar 命名实例名、STAT 引用的名字）都不含 `Source`，也不提上游族名
    `Source Sans` / `DM Mono`（只比字母和数字、忽略大小写，`DM-Mono`、`DM_Mono` 也算）。生成脚本在写盘前做这项复核，不过就不产出。
- **§2 署名**：nameID 0（版权）、7（商标声明，只有 Source Sans 3 带：「Source is a trademark of Adobe in the United
  States and/or other countries.」）、13（OFL 许可证声明）、14（OFL 许可证网址）与上游**逐字相同**，上游缺 13 时补上。
  nameID 7 写着 `Source`，但它是商标归属声明，不是呈现给用户的字体名，逐字保留，不参与上面的名字断言；
  nameID 0 同理（OFL 惯例的版权行本身就含 `with Reserved Font Name` 字样）。
  OFL 全文另由打包脚本放进发布 zip 的 `LICENSES/`。
- 另两款不受影响：**Space Grotesk 无保留字体名**；**Noto Sans SC 的保留字体名也是 `Source`**，
  但分发名与 `name` 表里署名以外的记录都不含它，故两者沿用上游家族名，`name` 表不改写。

引用这些字体时请用**分发名**（`Bridge Sans` / `Bridge Mono`）；上游家族名只出现在「来源说明」语境里。

## 字重

只内嵌界面真要用的字重，`styles.css` 里 `font-synthesis: none`：请求的字重字体里没有时，直接用该字体已有的那一档，不合成伪粗体。

- **Bridge Sans**：保留 wght 可变轴，用 fontTools `varLib.instancer` 从上游的 200–900 收窄到 **400–700**
  （默认实例 400；命名实例 400 / 500 / 600 / 700；OS/2 的 usWeightClass 与 fsSelection 的 REGULAR 位按 400 Regular 写），
  `@font-face` 声明 `font-weight: 400 700`，界面用 400 与 600。
- **Bridge Mono**：DM Mono 上游只有 300 / 400 / 500 三档静态文件，读数统一用 **Medium 500**（与同系列插件一致）；
  `@font-face` 声明 `font-weight: 400 500`，区间内的请求都落到这一档内嵌字形。`styles.css` 里 `.vb-num` 的
  `word-spacing: -0.4em` 按它的空格宽 0.6em 算，换字体时要一起改。
- **Space Grotesk** 只有 600 一档；**Noto Sans SC** 为可变字重，CJK 字重跟随元素；wght 轴保留上游的
  100–900 不收窄（收窄会把各字重的变化量重新取整，汉字轮廓跟着挪），各字重的轮廓与前进宽度和上游逐点相同。

## 垂直度量

`line-height: normal` 时，行盒高度与基线位置取自首选字体的 ascender / descender / line gap。上一版两款子集都是
1025 / -275 / 0（单位 1/1000 em），Source Sans 3 与 DM Mono 上游分别是 1000 / -326 / 0 与 992 / -310 / 0；原样分发的话
7.5–16px 里不少字号的行盒会差 1px、基线跟着挪，中文界面的布局就变了。所以生成时把上一版的值直接写进两款字体：
`scripts/fetch_fonts.py` 的 `set_line_metrics()` 把 hhea 与 OS/2 typo 的三项都写成 1025 / -275 / 0、置 USE_TYPO_METRICS，
usWinAscent / usWinDescent 只放大不缩小（现为 1025 / 326 与 1025 / 310，不裁字形）；`scripts/check-font-names.py`
（判据 6）断言分发文件确实如此。

不用 CSS 的 `ascent-override` / `descent-override` / `line-gap-override`：macOS 的 WKWebView 用的是系统 WebKit，
WebKit 很晚才支持这三项描述符（[WebKit bug 219735](https://bugs.webkit.org/show_bug.cgi?id=219735)），插件支持的
macOS 11 起的不少系统版本都会忽略它们。度量写在字体文件里，WebView2（DirectWrite 在置了 USE_TYPO_METRICS 时读
OS/2 typo）和 WKWebView（CoreText 读 hhea）都按同一组值排版，上一版子集也是这么带的。Edge 实测：中文界面在设备像素比
1 / 1.5 / 2 下，停止与传输中两种状态的卡片 33%–300% 各缩放档，换这两款字体前后，元素框的位置与大小、每个汉字的字框都相同。
例外是后来补进 Noto Sans SC 子集的 26 个汉字和全角问号：它们原来回退到系统中文字体，改由内嵌字形显示后，
含这些字的文案（「缓冲延迟」「等待连接」、等待状态的提示句）在部分缩放档位会差 1–2px，缩放确认弹窗高了 4px。

## 保留的 OpenType 特性

子集用 fontTools 的默认特性表，浏览器默认开启的特性（`kern` / `liga` / `calt` / `ccmp` / `locl` / `mark` / `mkmk` /
`rvrn` 等）都在里面；查找表随字形一起裁剪，子集里用不到的会被裁掉。当前分发文件里实际剩下：
Bridge Sans = GSUB `ccmp` `dnom` `frac` `liga` `locl` `numr`、GPOS `kern`；Bridge Mono = GSUB `frac` `locl`
（DM Mono 本来就没有 `kern` / `liga`，组合附加符号不在字符集里，所以 `mark` / `mkmk` 没有可留的查找）；
Noto Sans SC = GSUB `ccmp` `liga` `locl` `vert` `vrt2`、GPOS `halt` `kern` `vhal` `vpal`（上游的 `palt` / `pwid` / `fwid` /
`hwid` / `dlig` / `aalt` 等默认关闭的特性不在默认特性表里，已去掉；界面要用时先改生成脚本）。
不改字形设计与 hinting（DM Mono 的 hinting 原样保留，Source Sans 3 的可变 TTF 上游未 hint）。Bridge Mono 每个字形的
轮廓与前进宽度都与上游相同；Bridge Sans 在默认字重 400 下前进宽度与上游一致，收窄轴时 fontTools 要把各字重的变化量
相对新的默认实例重新取整成整数，500 / 600 / 700 下约 20 个字形的前进宽度与上游同字重实例差 1/1000 em、
轮廓坐标差不到 2/1000 em（16px 下约 0.03px，看不出）。

## 重新生成

字形有增改时（新增 UI 文案 / 语言，`check-font-coverage.py` 报缺字）重新子集；禁止手改 woff2。

```bash
pip install "fonttools[woff]"      # 本地子集化的三款需要 fontTools + brotli
python scripts/fetch_fonts.py --only BridgeSans.woff2 BridgeMono.woff2 NotoSansSC.woff2
```

- **来源与校验**：Bridge Sans 下载 adobe-fonts/source-sans release `3.052R` 的资产 `VF-source-sans-3.052R.zip`，
  取其中 `VF/SourceSans3VF-Upright.ttf`；Bridge Mono 下载 google/fonts 提交
  `bd8f81ddb5c74d5c8897b36ad88b440266245103` 的 `ofl/dmmono/DMMono-Medium.ttf`；Noto Sans SC 下载同一提交的
  `ofl/notosanssc/NotoSansSC[wght].ttf`（约 17 MB）。zip、zip 里的 TTF、另两个 TTF 的 sha256 都钉在
  `scripts/fetch_fonts.py` 的 `SOURCES` 里，任一不符即失败、不产出。
- **离线 / 缓存**：`--cache-dir <目录>` 指向放着 `VF-source-sans-3.052R.zip`、`DMMono-Medium.ttf`、
  `NotoSansSC-wght.ttf` 的目录，
  脚本优先用它（照样校验 sha256），没有就下载、校验后存进去。缓存目录放仓库外。
- **只重生成指定文件**：`--only` 后跟文件名。`SpaceGrotesk.woff2` 仍走 Google Fonts CSS2
  `text=` 接口（Google 返回的子集会随上游更新而变），不需要时不要重生成它。
- **可复现**：同样的源文件与同版本的 fontTools / brotli 产出逐字节相同的文件（不重算时间戳）。当前文件由
  fontTools 4.60.1 + brotli 1.2.0 生成；`--verify` 重新生成但不写盘，与本目录现有文件逐字节比较：

  ```bash
  python scripts/fetch_fonts.py --only BridgeSans.woff2 BridgeMono.woff2 NotoSansSC.woff2 --verify
  ```

- `--print-charset` 只打印字符集与每个额外字符的出处，不联网、不写文件。

改字符集：改 `scripts/fetch_fonts.py` 的 `LATIN` / `BRIDGE_TYPOGRAPHY`（界面文案里的字符会自动并进来），重跑后
更新上面的表。生成脚本写盘前对两款改名字体做复核（呈现名无保留字体名 / 上游族名、署名逐字不变、字符集全覆盖、
可变轴范围与字重 / 样式位、垂直度量正确），对 Noto Sans SC 复核署名、保留字体名、字符集，以及可变轴与垂直度量同上游，
任何一条不过都直接失败。改完再跑下面的检查（本地 gate 与 `compliance` workflow 都会跑）：

```bash
python scripts/check-font-names.py              # name 表：保留字体名、改名是否干净、署名、nameID 0 与 NOTICES 表逐格相等；改名字体的垂直度量（gate 3b2）
python scripts/check-font-coverage.py           # 缺字：界面文案用到的字符在分发字体里都有字形（gate 3b3）
python scripts/check-font-names.py --self-test  # 两个检查各自的自测：改坏的临时拷贝必须变红（gate 3b3）
python scripts/check-font-coverage.py --self-test
```

> 新增字体家族时，除了本表与 `THIRD-PARTY-NOTICES.md`（含「分发文件 nameID 0」表），还要把它登记进
> `scripts/fetch_fonts.py` 的 `OUTPUTS` 与 `scripts/check-font-names.py` 的 `RESERVED`；要改名分发的，再同时登记进
> `fetch_fonts.py` 的 `RENAME` 与 `check-font-names.py` 的 `RENAMED`（后者决定改名与垂直度量两条判据管哪些文件）；
> 本地子集化但不改名的，登记进 `fetch_fonts.py` 的 `PLAIN_RFN` 与 `check-font-names.py` 的 `UPSTREAM_LAYOUT`。
> 本地子集化的还要在 `SOURCES` 里钉好来源——
> 目录里出现未登记的 `.woff2` 或两边登记不一致都会直接让门禁失败。
> 注意：`Noto Sans SC` 只挂在 `--ff-sans/--ff-mono/--ff-grotesk` 三条栈的**拉丁字体之后**——
> 拉丁字体无 CJK 字形，浏览器按栈逐字回退到 Noto，离线确定性渲染、不依赖宿主系统 CJK 字体。
