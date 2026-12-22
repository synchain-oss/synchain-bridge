# Third-Party Notices

本文件列出 Synchain Bridge 分发产物中随附的第三方依赖的许可证信息。
每条许可证结论均以**实际安装/链接版本对应的上游许可证原文**逐条核实(核验出处见末列,均为可公开访问的上游权威来源:
版本 tag 下的 LICENSE 文件、上游官网许可页或包分发页),无「待验证」项。
静态链接闭包经机器枚举 vcpkg x64-windows-static 实际安装的全部包(ixwebsocket + 传递依赖),与 08 §3.1 表一致;
ixwebsocket / mbedtls / zlib 三行的版本、以及**闭包集合本身**(本 triplet 下 `install ok installed` 的非 feature 段不得超出这三个包,
多出即红并打印实际闭包)另由 `scripts/assert-vcpkg-installed.ps1`(本地 gate 4b 与 CI 同一份)在每次 configure 后对照实际装进
`vcpkg_installed` 的内容断言 —— 「机器枚举全部包」自此有机器兜底;升 `vcpkg.json` 的 baseline 时,本表与该脚本里的期望版本表同步改。
**闭包按平台、按格式不同**:标注「仅 Windows 构建」的条目不进 macOS 产物,标注「仅 AAX 产物」的条目不进 VST3 / AU 产物;四个闭包的定义见下方「说明」的闭包一条。

| 依赖 | 版本 | 许可证(SPDX) | URL | 核验来源(上游许可证原文) |
|---|---|---|---|---|
| JUCE Framework(静态链接) | 8.0.8 | AGPL-3.0-or-later(双授权:AGPLv3 / 商业;本项目取 AGPLv3) | https://github.com/juce-framework/JUCE | tag 8.0.8 的 LICENSE.md:https://github.com/juce-framework/JUCE/blob/8.0.8/LICENSE.md(原文:"The JUCE Framework modules are dual-licensed under the AGPLv3 and the commercial JUCE licence") |
| JUCE JS helper(web/js/juce/*.js) | 随 JUCE 8.0.8 | AGPL-3.0-or-later(双授权) | https://github.com/juce-framework/JUCE | 文件头 "Copyright (c) Raw Material Software Limited"(web/js/juce/index.js、check_native_interop.js 第 4–5 行)+ 同上 LICENSE.md |
| ixwebsocket(静态链接;**两平台均钉到内容级**——Windows:vcpkg `x64-windows-static` manifest 模式,`vcpkg.json` 的 `builtin-baseline` 钉 microsoft/vcpkg 的 40 位 commit(该 baseline 下 port = 12.0.1)+ `overrides` 12.0.1 双保险 / macOS:CMake `FetchContent`,由 `IXWEBSOCKET_TAG` 钉死到 tag v12.0.1 对应的 40 位 commit SHA) | 12.0.1(两平台同版本) | BSD-3-Clause | https://github.com/machinezone/IXWebSocket | tag v12.0.1 的 LICENSE.txt:https://github.com/machinezone/IXWebSocket/blob/v12.0.1/LICENSE.txt(首行 "Copyright (c) 2018 Machine Zone, Inc. All rights reserved.",正文为 BSD 三条款) |
| mbedtls(ixwebsocket 内置 TLS,静态链接;**仅 Windows 构建**) | 3.6.5 | Apache-2.0 OR GPL-2.0-or-later(双授权) | https://github.com/Mbed-TLS/mbedtls | tag mbedtls-3.6.5 的 LICENSE:https://github.com/Mbed-TLS/mbedtls/blob/mbedtls-3.6.5/LICENSE(双授权声明见文件首 2 行:"provided under a dual Apache-2.0 OR GPL-2.0-or-later license",两份全文附于其后,取哪一份由使用者选择) |
| zlib(ixwebsocket 传递依赖,vcpkg 静态链接;**仅 Windows 构建**) | 1.3.2 | Zlib | https://zlib.net | tag v1.3.2 的 LICENSE:https://github.com/madler/zlib/blob/v1.3.2/LICENSE(版权行 "(C) 1995-2026 Jean-loup Gailly and Mark Adler")。zlib.net 的许可页永远反映官网**当前**版本,会随上游发版与本表锁定的 1.3.2 脱钩,故只列作项目 URL、不作核验出处 |
| Microsoft WebView2 SDK(静态 loader;**仅 Windows 构建**) | 1.0.2957.106 | BSD-3-Clause(Microsoft) | https://www.nuget.org/packages/Microsoft.Web.WebView2 | 该版本 NuGet 包的 License 页(即包内 LICENSE.txt 原文):https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.2957.106/License(BSD 三条款,版权归 Microsoft) |
| Space Grotesk(子集 web/fonts/SpaceGrotesk.woff2) | Google Fonts text= 子集 | OFL-1.1(无 Reserved Font Name) | https://github.com/google/fonts/tree/ade3d1533e06b2b1462ffcde8e08b129627ca360/ofl/spacegrotesk | 固定 commit 下的 OFL.txt:https://github.com/google/fonts/blob/ade3d1533e06b2b1462ffcde8e08b129627ca360/ofl/spacegrotesk/OFL.txt(首行「Copyright 2020 The Space Grotesk Project Authors (https://github.com/floriankarsten/space-grotesk)」) |
| Source Sans 3(来源家族;子集按 §3 改名分发 web/fonts/BridgeSans.woff2 / family "Bridge Sans") | 3.052(官方 release tag 3.052R 的可变字体,本地 fontTools 子集化) | OFL-1.1(Reserved Font Name "Source") | https://github.com/adobe-fonts/source-sans/releases/tag/3.052R | tag 3.052R 的 LICENSE.md:https://github.com/adobe-fonts/source-sans/blob/3.052R/LICENSE.md(首行「Copyright 2010-2022 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'. All Rights Reserved. Source is a trademark of Adobe in the United States and/or other countries.」);源文件 = 该 release 的资产 VF-source-sans-3.052R.zip(sha256 `d8e2ac355e06e6a0f0e0a0b1ac0c2451afa707584d7bb9d6b11ef9e4b749904c`)里的 VF/SourceSans3VF-Upright.ttf(sha256 `1147db9a3f0edd4956068de77930148acce2742dd76d57f7239b2b1c687ac63f`;tag 对象 5d173ba058bda87bcff2bb2d53b9d2c59d440ff6 指向提交 ed1808970eb3c7301c9a523bee26473ba0bb62fa,该提交 VF/ 目录下的同名文件与它逐字节相同) |
| DM Mono(来源家族;子集改名分发 web/fonts/BridgeMono.woff2 / family "Bridge Mono") | 1.000(Medium 静态 500,本地 fontTools 子集化) | OFL-1.1(无 Reserved Font Name) | https://github.com/google/fonts/tree/bd8f81ddb5c74d5c8897b36ad88b440266245103/ofl/dmmono | 固定 commit 下的 OFL.txt:https://github.com/google/fonts/blob/bd8f81ddb5c74d5c8897b36ad88b440266245103/ofl/dmmono/OFL.txt(首行「Copyright 2020 The DM Mono Project Authors (https://www.github.com/googlefonts/dm-mono)」);源文件 = 同一 commit 的 ofl/dmmono/DMMono-Medium.ttf(sha256 `fd327daf461db87b44a87def475d251bf03b997f7c07d9680592d75dbbfaad0b`) |
| Noto Sans SC(子集 web/fonts/NotoSansSC.woff2) | 2.004(可变字体,本地 fontTools 子集化) | OFL-1.1(Reserved Font Name "Source") | https://github.com/google/fonts/tree/bd8f81ddb5c74d5c8897b36ad88b440266245103/ofl/notosanssc | 固定 commit 下的 OFL.txt:https://github.com/google/fonts/blob/bd8f81ddb5c74d5c8897b36ad88b440266245103/ofl/notosanssc/OFL.txt(首行「Copyright 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'」);源文件 = 同一 commit 的 ofl/notosanssc/NotoSansSC[wght].ttf(sha256 `a3041811a78c361b1de50f953c805e0244951c21c5bd412f7232ef0d899af0da`) |
| Avid AAX SDK(随 JUCE 8.0.8 位于 `modules/juce_audio_plugin_client/AAX/SDK`,以源码形式编进 AAX 产物;**仅 AAX 产物**) | 2.8.0(`AAX_Version.h`:`AAX_SDK_CURRENT_REVISION 20208000`) | GPL-3.0-only(双授权:Avid 商业许可(Avid AAX SDK License Agreement)/ GPL v3;本项目取 GPL v3) | https://developer.avid.com/aax | tag 8.0.8 的 SDK LICENSE.txt:https://github.com/juce-framework/JUCE/blob/8.0.8/modules/juce_audio_plugin_client/AAX/SDK/LICENSE.txt(原文:"The AAX SDK is subject to commercial or open-source licensing." 与 "Or: You may also use this code under the terms of the GPL v3";只写 v3、未写 "or later",故取 GPL-3.0-only) |
| pluginval(仅 CI 下载执行) | v1.0.4 | GPL-3.0-or-later | https://github.com/Tracktion/pluginval | 仅 CI 使用,不链接进 .vst3、不分发(08 §3.1 定论) |

## 说明

- WebView2 Runtime(Evergreen):不随本仓库分发。插件通过静态 loader(上表 SDK 项)加载宿主机器上已安装的
  WebView2 Runtime(Windows 平台组件 / 系统库,运行时由微软 Evergreen 引导器安装),故 Runtime 不进第三方声明闭包。
  这与 U2「不附 LICENSE-EXCEPTION.md,依赖 GPLv3 系统库例外默认解释」一致。
- **各产物的第三方闭包**(按平台、按格式核算;macOS 与 Windows 不同):
  - **闭包按差集派生,不另行枚举**。分四个闭包(「仅 AAX 项」= 上表唯一标注「仅 AAX 产物」的 Avid AAX SDK):
    - **Windows VST3** = 上表全部条目 − 仅 AAX 项;
    - **Windows AAX** = 上表全部条目;
    - **macOS VST3 / AU** = 上表全部条目 − 标注「仅 Windows 构建」的三项(mbedtls / vcpkg zlib /
      Microsoft WebView2 SDK)− 仅 AAX 项;
    - **macOS AAX** = 上表全部条目 − 标注「仅 Windows 构建」的三项。
    其中 JUCE 与 JUCE JS helper、ixwebsocket、
    以及四份 OFL-1.1 字体子集(SpaceGrotesk / BridgeSans(Source Sans 3)/ BridgeMono(DM Mono)/ NotoSansSC)**同样进 macOS 的
    `.vst3`、`.component` 与 `.aaxplugin`**并随之分发 —— `juce_add_binary_data(SynchainBridgeWebAssets ...)`
    与 `target_sources` 都不按平台分支,web 资源(含字体与 AGPL 的 JUCE JS helper)两平台完全相同。
    (`pluginval` 一项只在 CI 执行、不链接不分发,两平台皆然。)
  - 这条**刻意写成差集而非正向清单**:正向枚举一旦漏项,读者据此做 OFL §3 / AGPL 的分发合规判断就会漏项;
    差集则随上表自动闭合。
  - **mbedtls / vcpkg zlib / Microsoft WebView2 SDK 三项不进 macOS 产物**:mac 侧 `USE_TLS=OFF`
    (桥 #2 只在 `127.0.0.1` 上服务明文 `ws://`)故不链接 mbedtls,也不需要 Security.framework;
    WebView2 是 Windows 专属,mac 的 UI 走系统 WKWebView。
  - **zlib**:mac 侧 `USE_ZLIB` 保持上游默认 ON(与 vcpkg port 一致,permessage-deflate 行为跨平台不漂移),
    但链接的是 **macOS SDK 自带的系统 libz**,不随本仓库分发 —— 与上面 WebView2 Runtime 同一处理:
    平台系统库不进第三方声明闭包(U2 的 GPLv3 系统库例外默认解释)。上表的 zlib 条目只覆盖 Windows 侧
    vcpkg 静态链接的那一份。
  - WKWebView / AudioUnit 等 Apple 框架同属 macOS 系统库,不进闭包、不随分发。
- 字体子集化 = 对字体的修改(OFL 1.1 意义上的 Modified Version)。**RFN 逐家族核验**(OFL 1.1 §3
  Reserved Font Name;核验依据 = 各家族上游许可证文本(OFL.txt / LICENSE.md)的版权行,见上表末列):
  - **Space Grotesk**:上游版权行**不含** "with Reserved Font Name",即无 RFN,子集命名不受限
    → 分发名沿用 SpaceGrotesk.woff2 / family 'Space Grotesk',二进制原样分发。
  - **Source Sans 3**:RFN = "Source"。§3 限制的对象是**呈现给用户的主字体名**
    (LICENSES/OFL-1.1.txt 原文:"This restriction only applies to the primary font name as
    presented to the users"),即字体 `name` 表里的家族名 / 全名 / PostScript 名,**不只是文件名
    与 CSS family**。故本仓子集在两层都去掉了 RFN:
    - 外层:文件名 BridgeSans.woff2,`@font-face` family 'Bridge Sans',`web/styles.css` 字体栈与
      `CMakeLists.txt` 的 BinaryData 源列表同步改名;
    - 二进制内:`scripts/fetch_fonts.py` 的 `rename_font()` 用 fontTools 重写 `name` 表 —— nameID 1 / 2 / 3 / 4 / 6
      (家族名、子族名、唯一 ID、全名、PostScript 名)写成 Bridge Sans / Regular / `3.052;Synchain;BridgeSans-Regular` /
      Bridge Sans Regular / BridgeSans-Regular,nameID 25(可变字体 PostScript 名前缀)写成 BridgeSans,保留的四个
      命名实例(400 / 500 / 600 / 700)的 PostScript 名写成 BridgeSans-Regular / -Medium / -Semibold / -Bold。
      改名后署名以外的**每一条** name 记录(含 fvar 命名实例名与 STAT 引用的 ≥256 名字)都不含 "Source"
      (大小写不敏感),也不含上游族名 "Source Sans"。
  - **DM Mono**:上游版权行不含 "with Reserved Font Name",OFL.txt 别处也没有指定 RFN,即无 RFN。
    子集仍改名为 Bridge Mono(文件名 BridgeMono.woff2、family 'Bridge Mono'、`name` 表 nameID 1 / 3 / 4 / 6 / 16 / 17 =
    Bridge Mono Medium / `1.000;Synchain;BridgeMono-Medium` / Bridge Mono Medium / BridgeMono-Medium / Bridge Mono / Medium):
    这不是许可要求,是让 CSS 族名不随上游字体变;要改就改干净,署名以外的 name 记录不再提 "DM Mono"
    (只比字母和数字、忽略大小写,"DMMono"、"DM-Mono"、"DM_Mono" 都算)。
  - **两款改名字体的署名不动**(§2):nameID 0(版权行)、7(商标声明,只有 Source Sans 3 带:
    "Source is a trademark of Adobe in the United States and/or other countries.")、13(OFL 许可证声明)、
    14(OFL 许可证网址)与上游逐字相同,生成脚本对它们做前后比对,上游缺 13 时补上 OFL 声明(这两款上游都带 13)。
    nameID 7 写着 "Source",但它是商标归属声明而不是呈现给用户的字体名,§3 管不到它;删掉它反而丢掉上游的
    商标归属,所以与版权行一样逐字保留,不参与 RFN 与上游族名断言。厂商 / 设计师 / 网址记录(nameID 8 / 9 / 11 / 12)
    不含上游族名,原样保留。上表「来源家族」列写 Source Sans 3 / DM Mono 原名也是为了署名可追溯。
  - **Noto Sans SC**:RFN = "Source"。分发名 NotoSansSC.woff2 / family 'Noto Sans SC' 与其 name 表
    内署名以外的记录均不含 "Source",不触发 §3 限制,无需改名;子集只裁字形,name 表(含 nameID 7 商标声明)不改写
    (注:"Noto" 为 Google 商标,非 RFN;其 nameID 0 里的 "Reserved Font Name 'Source'" 是上游版权
    声明原文,属 §2 署名,不是分发名)。它与 Source Sans 3 的 RFN 相同(都出自 Adobe 的 Source 字体家族),
    处理不同只是因为 Noto Sans SC 的分发名里本来就没有 "Source"。
  - **§3 结论**:四款字体**呈现给用户的主字体名**(name 表署名以外的全部记录 + 文件名 + CSS family)
    均不含各自上游的 RFN,OFL 1.1 §3 已满足;两款改名字体也不残留上游族名。机器复核(勿只 grep 二进制 ——
    woff2 是 brotli 压缩的,grep 不命中并不等于名字已清除)由 `scripts/check-font-names.py` 逐条断言,
    并接进本地 gate 与 `compliance` workflow,不靠人工记得跑;它同时断言每个字体的 nameID 0 与下面
    「分发文件 nameID 0」表里该文件那一格逐字相等(只认这张表:表缺失、少一行、多一行或任一格不符都判红):

    ```bash
    pip install fonttools brotli
    python scripts/check-font-names.py
    ```

  - **分发文件 nameID 0**(各字体 `name` 表里的版权行,逐字照录。与上表末列的上游许可证首行措辞不同,
    两者都是上游原文:许可证文本的版权行随 OFL 全文一起适用,字体文件里带的是这一行):

    | 文件 | nameID 0 |
    | --- | --- |
    | `web/fonts/SpaceGrotesk.woff2` | `Copyright 2020 The Space Grotesk Project Authors (https://github.com/floriankarsten/space-grotesk)` |
    | `web/fonts/BridgeSans.woff2` | `© 2023 Adobe (http://www.adobe.com/), with Reserved Font Name ‘Source’` |
    | `web/fonts/BridgeMono.woff2` | `Copyright 2020 The DM Mono Project Authors (https://www.github.com/googlefonts/dm-mono)` |
    | `web/fonts/NotoSansSC.woff2` | `(c) 2014-2021 Adobe (http://www.adobe.com/), with Reserved Font Name 'Source'.` |

  - **本地子集化的三款相对上游的改动**(Modified Version 改了什么):
    - Bridge Sans:取 release 3.052R 的 VF/SourceSans3VF-Upright.ttf;子集到界面用到的拉丁字符(可打印 ASCII、
      法语重音字母与连字、« » ‘ ’ “ ”、U+202F / U+00A0、– — … ° × · −,以及界面文案里出现的其余非汉字字符,
      字符表与提取规则见 `scripts/fetch_fonts.py`);wght 轴由 200–900 收窄到 400–700(默认实例由 200 改为 400,
      200 / 300 / 900 三个命名实例随之去掉,OS/2 的 usWeightClass 与 fsSelection 的 REGULAR 位跟着改成 400 Regular);
      保留浏览器默认开启的 OpenType 特性(kern / liga / ccmp / locl 等,子集里用不到的查找表随字形裁掉);按上文改名。
    - Bridge Mono:取 google/fonts 固定提交的 DMMono-Medium.ttf(静态 500);同一字符集子集化;上游没有
      U+202F(窄不换行空格),把它映射到 U+00A0 的字形;按上文改名。
    - Noto Sans SC:取 google/fonts 固定提交的 NotoSansSC[wght].ttf,只裁字形 —— 子集到原有拉丁字符表加界面文案里
      出现的全部汉字与全角标点;wght 轴(100–900)、垂直度量与 name 表不动,保留下来的字形在各字重下的轮廓与前进宽度和上游逐点相同;
      OpenType 特性按 fontTools 默认特性表保留,默认关闭的 aalt / dlig / fwid / hwid / palt / pwid 等去掉。
    - 改名的两款都不改字形设计与 hinting(DM Mono 的 hinting 原样保留,Source Sans 3 的可变 TTF 上游未 hint)。水平度量:
      Bridge Mono 每个字形的轮廓与前进宽度都与上游相同;Bridge Sans 在默认字重 400 下前进宽度与上游一致,但收窄轴时
      fontTools 要把各字重的变化量相对新默认实例重新取整成整数,500 / 600 / 700 下约 20 个字形的前进宽度与上游同字重
      实例差 1/1000 em、轮廓坐标差不到 2/1000 em(16px 下约 0.03px,看不出)。
    - 改名的两款的垂直度量都改成上一版子集的值:hhea 与 OS/2 typo 的 ascender / descender / lineGap 由上游的
      1000 / -326 / 0(Source Sans 3)、992 / -310 / 0(DM Mono)改为 1025 / -275 / 0,OS/2 fsSelection 置
      USE_TYPO_METRICS,usWinAscent 由上游值放大到 1025(usWinDescent 保持上游的 326 / 310);这样界面行高与基线与
      换字体前一致。由 `scripts/fetch_fonts.py` 的 `set_line_metrics()` 写入,`scripts/check-font-names.py` 断言。
    - 子集是否仍覆盖界面文案由 `scripts/check-font-coverage.py` 断言(本地 gate 3b3 与 `compliance` workflow)。
  - **§2 署名随分发**:「每份拷贝都包含上述版权声明与本许可证」的要求经三条路径满足 ——
    (a) name 表里逐字保留的署名记录(nameID 0 / 7 / 13 / 14,以各文件实际带的为准);(b) 本文件;
    (c) `LICENSES/OFL-1.1.txt`,由各打包脚本
    (`scripts/package.ps1` / `package-macos.sh` / `package-aax.ps1` / `package-aax-macos.sh`)复制进发布 zip
    根目录的 `LICENSES/` 并在打包后逐个断言存在(缺一即失败)。
  - **条款编号更正**:OFL-1.1 的 **§4 是禁止背书条款**(不得用版权人 / 作者的名义为 Modified Version
    背书或做广告),要求随拷贝附版权声明与许可证的是 **§2**。本文件与 `web/fonts/README.md` 早前把
    这两条编号写反(本仓字体改名的 `chore(fonts)` 提交 message 同,见 CHANGELOG「[1.5.0] → 文档 /
    合规」的字体条目),现已更正。
- **JUCE 的 AGPLv3 全文随包附带**:JUCE Framework 与 JUCE JS helper(上表前两行)取 AGPLv3 选项,许可证全文即
  `LICENSES/AGPL-3.0-or-later.txt`,自 v1.6.2 起由上述四个打包脚本复制进每个发布 zip 根目录的 `LICENSES/`,打包后断言存在
  (缺了即失败)。
- 字体 OFL 全文见 LICENSES/OFL-1.1.txt;各家族版权行以上表末列固定 commit / release tag 下的上游许可证文本为准。
- **AAX 二进制整体按 GPLv3 分发**:Avid AAX SDK 只给出商业许可与 GPL v3 两种选项,本项目取 GPL v3,
  所以含 SDK 的 AAX 产物整体按 GPL 第 3 版分发(SDK 只授权 v3,所以 AAX 产物整体只能按 v3、不带「或更新版本」;
  JUCE 部分照旧适用上表的 AGPLv3,与 VST3 / AU 产物相同)。GPL 全文即 AAX zip 根目录里的 `LICENSE.txt`
  (由仓库根 `LICENSE` 复制,内容为 GPL 第 3 版全文),zip 内 `INSTALL-AAX.txt` 的许可证一节指向本条。
  (仓库不另放 GPL-3.0-only 的许可证文本文件:SDK 不在本仓库里,没有任何入库文件声明这个 SPDX 标识,放进去只会让
  `reuse lint` 报未使用的许可证。)
- **Windows AAX 产物里的 JUCE AAX 封装是构建期改动版**:`CMakeLists.txt` 在 configure 期读 JUCE 8.0.8 的
  `modules/juce_audio_plugin_client/juce_audio_plugin_client_AAX.cpp`,应用上游 JUCE 提交
  [`20872887e`](https://github.com/juce-framework/JUCE/commit/20872887e7b8e889b192cb3c4a435c99ec4e16e8)(修 Windows
  非 100% 显示缩放下的编辑器尺寸),把修改后的源码生成到构建目录(`<构建目录>/_deps/juce-aax-patched/`,文件头注明改动与来源)
  并替代原文件编进 AAX 目标;JUCE 目录本身不改,VST3 / AU 与 macOS AAX 产物不含此改动。改动后的文件仍属上表 JUCE 行的
  AGPLv3 部分;完整对应源码 = 本仓库(含生成规则)+ 上游 JUCE 8.0.8,按 `docs/build-windows.md` 的步骤即可复现。
  升到 JUCE 9(已含该提交)时移除此补丁。
- **PACE wraptool 与 iLok** 只在维护者本机做签名时使用:这两个工具本身不随任何产物分发、不进 CI,更不入库。
- **Avid DigiShell / AAX Validator 与相关测试计划**是 Avid 向 AAX 开发者提供、按 Avid 条款使用的材料:不入库、
  不分发,CI 不下载;仓库只保留我们自己写的调用方式与判据说明。
- **商标**:Avid、Pro Tools 与 AAX 是 Avid Technology, Inc. 的商标或注册商标;PACE 与 iLok 是 PACE Anti-Piracy, Inc.
  的商标;VST 是 Steinberg Media Technologies GmbH 的商标。Synchain Bridge 是独立项目,与 Avid 无隶属、赞助或背书关系。
