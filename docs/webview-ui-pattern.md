# WebView UI 复刻清单（供 SCVB T26 直接引用）

> 目标读者：要从本仓复制「JUCE 8 + WebView2 玻璃拟态插件 UI」骨架的 SCVB 实施者。
> 用法：下面每一条给出**要复制哪些文件的哪些段落**（Bridge 仓内路径 + 符号 / 构造名定位）+ **坑**。
> 全文不写行号——§C 的教训同样适用于 §A/§B：失准的行号引用不会自证失效，读者照着跳过去只会落在别的段落上；
> 符号名则可随手 grep 复核。SCVB 按需逐字复制 / 改名复用；SCVB 侧设计盒定值（Output 1180×780、Input 460×560）
> 与事件/函数集按 SCVB 自己的契约重新设计，**只复用机制，不复用内容**。
>
> 与 SCVB 架构文档 01 §6.1 的复用清单逐条对应，映射表见文末「§D」。

## 0. 最小可复刻文件集（总览）

| 层 | 文件 | 作用 |
|---|---|---|
| C++ 装配 | `src/WebViewEditor.cpp` / `.h`、`src/BridgeApi.h` | WebView2 装配 / 探测 / 兜底 / resource provider / 原生桥 / Timer 节流 |
| 前端 | `web/index.html`、`web/styles.css`、`web/bridge.js`、`web/i18n.js` | 玻璃拟态卡片 + 双后端桥 + 三语字典 |
| JUCE 前端 helper | `web/js/juce/index.js`、`web/js/juce/check_native_interop.js` | JUCE 官方原生集成 helper（原样搬，不改） |
| 构建 | `CMakeLists.txt`（节选） | 静态 CRT / WebView2 NuGet / binary_data 嵌入 / 编译宏 |

---

## §A C++ WebView 装配（`src/WebViewEditor.cpp` / `.h`）

> 本仓已含**开窗遮挡闸**（SL-386，占位 + 首帧信号放行），纯逻辑与判据见 `src/WebViewRevealGate.h`
> 与 `web-preview/reveal-first-frame.test.mjs`；SCVB 是这套机制的上游（SL-370/376/378），勿重复实现。
>
> ⚠ **照搬时最容易漏的一件（SL-421 实际漏过一轮）**：开窗那几帧的白是**三层**，遮挡闸只是
> 其中一层；缺任何一层都还是会看到白，而且**没有任何一格判据会自动红**。
>
> - **①-a 控制器建好之前** —— `BridgeWebView::paint`：先调基类（fallbackPaint 的白 + 控制器
>   重试泵，**必须**调），再整块盖占位。
> - **①-b 控制器已建好、页面还没画出来** —— `makeOptions()` 里的 `wv2.withBackgroundColour(...)`
>   （= WebView2 的 `DefaultBackgroundColor`）。**不设就是全透明**（JUCE 把默认构造的
>   `juce::Colour` 原样 put 进去）⇒ 露窗口的白。遮挡闸原先盖不到它（park 落在
>   `pageAboutToLoad`，而控制器在 `Navigate` 之前就建好并上屏；现在闸门在发起导航之前就挡住，
>   见下面「导航发出之前就挡住」，这一节在开窗路上不再上屏，本层留作纵深防御），①-c 也不替它
>   顶班。取值必须与占位渐变同源、且只能是纯色（这个属性没有渐变形态）⇒ 取渐变轴中点色
>   **现算**，别另写字面量。
> - **①-c 页面已开画、外链 css 还没到** —— `web/index.html` `<head>` 内联的 `html` 底。
>   ⚠ 正常路径上 `<link rel="stylesheet">` 是**渲染阻塞**的，那一段屏上其实是 ①-b；它确定
>   兜住的只有「外链取不到 / 加载失败」那条路。
>
> 另：JUCE 对 `QueryInterface(ICoreWebView2Controller2)` 取不到是**静默跳过**（没有 else、
> 没有日志、不看 HRESULT），所以 ①-b 必须配一行诊断（`webview2 default background: ...`），
> 否则「设了没生效」与「压根没设」在真机上分不开。
>
> ⚠ **「三层」是「底色层」的完整枚举，不是「开窗能看见的白」的完整枚举（SL-433）**：
> 三层全铺对了，屏上仍可能多一段白 —— **放行时机太早**时遮挡闸把窗口揭开，而 Chromium
> widget 一个像素都还没画，露的是它自己的 base background。那不是「少铺了一层底」，是时序
> 问题，①-b 也盖不住它（①-b 铺在**任何 web 内容之下**）。判据面也不同：底色那三层由
> `reveal-first-frame.test.mjs` 的 ① ⑤ 钉同源，时序这一段由同文件 ② 格钉「首帧信号必须
> 等 paint 记录到达才发」。详见 `src/WebViewRevealGate.h` 头注的「首帧信号什么时候发」。
>
> ⚠ **导航发出之前就挡住（Windows）**：JUCE 8.0.8 的 WebView2 后端在控制器建好的回调里，先按
> 组件**当前**边界摆好宿主窗口（可见、落在可视区里），然后才发导航；闸门若等 `pageAboutToLoad`
> 才挪窗，中间那一段宿主窗口就在屏上却没有内容，表现为「占位之后又闪一下白」。所以
> `beginLoadAttempt` 在 `goToURL` **之前**调 `RevealGate::holdBeforeNavigation()` 并落地边界。
> 照搬时要带齐的配套：① 挡住期间不起算超时（超时从导航开始算，这一段归看门狗）、首帧信号
> 忽略；② JUCE 的控制器创建重试泵挂在基类 paint 上，挪出可视区后不再被画到，要由定时器
> 代调**同一个**基类 paint（`BridgeWebView::pumpControllerCreation`，画进 1×1 软件小图，
> 别复刻 JUCE 的私有实现）；③ 前端桥就绪时若仍挡在导航之前，`onBridgeReady` 按导航开始补记，
> 否则闸门可能永远挪在外面。接线源钉在 `reveal-first-frame.test.mjs` ⑦ 格。
>
> 占位的**轮廓**也要与成品外壳同形：圆角（页面 `[data-card]` 的 `border-radius`，按缩放档位
> 缩放）+ 圆角之外的外圈底（页面 `#vst-root` 的径向底），由 `paintShellPlaceholder` 一个实现
> 画，取值与页面逐项对拍（`reveal-first-frame.test.mjs` ⑥ 格）。三个产品的外壳半径现在都是 20，
> 外圈色各不相同；照搬时两项都按自己页面取值，别套用本仓的数。

### 1. 设计盒常量 `kDesignW/kDesignH`
- **复制来源**：`src/WebViewEditor.cpp` 的 `kDesignW` / `kDesignH`（匿名命名空间常量）
- **坑**：这里硬编码了 460×560，与 `web/index.html` 的 `DESIGN_W`/`DESIGN_H` **双处硬编码**（本仓技术债）。SCVB 侧不得再双处硬编码——设计盒唯一真源放 `web/shared/design-box.js`，构建期生成 C++ 头文件（SCVB 01 §6.1 已明确）。改任何一处必须同步另一处。

### 2. 显式选 WebView2 后端（最关键的坑）
- **复制来源**：`src/WebViewEditor.cpp` 的 `makeOptions()` 里 `withBackend(WBC::Options::Backend::webview2).withWinWebView2Options(wv2)` 段
- **坑**：Windows 上**不显式选**，`getBackend()==defaultBackend`，JUCE 8 回退到旧 IE ActiveX 控件（Win32WebView），它不支持 resource provider / native 集成，把 `https://juce.backend/` 当真实网址导航 → 「无法打开此页」。编译宏（`NEEDS_WEBVIEW2` / `JUCE_USE_WIN_WEBVIEW2`）只让代码路径存在 + 链接 loader，**不切换后端**。仅在 Windows 设 webview2 后端，非 Windows（WKWebView / WebKitGTK）走系统默认。

### 3. WebView2 user-data 目录指向临时目录
- **复制来源**：`src/WebViewEditor.cpp` 的 `makeOptions()` 里 `withUserDataFolder(...)`（`juce::File::tempDirectory` 下的 `SynchainBridgeWV2`）
- **坑**：DAW 安装目录只读会导致 WebView2 初始化失败。必须给可写目录（`juce::File::tempDirectory` 下）。

### 4. 运行时探测 + 5s 看门狗 + 原生兜底面板
- **复制来源**：探测 `src/WebViewEditor.cpp` 的 `webView2RuntimeVersion()`（回**空串** = 没探到运行时，调用方 `beginLoadAttempt()` 判 `isEmpty()`；非 Windows 回哨兵 `"0"`）；看门狗 `timerCallback()` 里的 `kWatchdogBudgetMs` 判定；兜底面板 `FallbackPanel` 类、`showFallback()`、`retryWebView()`
- **坑**：
  - 探测用**前置声明** `GetAvailableCoreWebView2BrowserVersionString`，避免引 `<WebView2.h>`/`<windows.h>` 造成 include 路径与宏污染（文件头 `extern "C"` 块）。
  - 运行时**缺失** → 立即给可操作兜底面板（引导装 Runtime + 重试），不做无意义等待；运行时**在但 5s 看门狗超时**（冷启动慢）→ 也切兜底，文案不误报「运行时缺失」。
  - 兜底面板是固定像素布局，切兜底时把窗口放大到 ≥ 设计盒（`showFallback()` 里 `kDesignW/kDesignH` 比较），否则 33% 等小档位会裁掉按钮。

### 5. resource provider + MIME 映射
- **复制来源**：`src/WebViewEditor.cpp` 的 `provideResource()`、`mimeForExtension()`
- **坑**：
  - 用 `BinaryData::originalFilenames[i]` **原始文件名匹配**，而非手工猜 JUCE 生成的 mangled 符号名（`provideResource()` 内的匹配循环）。
  - MIME 必须覆盖 html/css/js/mjs/json/svg/woff2/woff/ttf/png；`mjs` 与 `js` 都要给 `text/javascript`——**ES module 必须 JS MIME**，否则浏览器拒载（`mimeForExtension()`）。
  - resource provider 的 origin 要匹配 `WBC::getResourceProviderRoot()`（`makeOptions()` 里 `withResourceProvider(...)` 的第二参）。

### 6. 首帧同步 seed（`withInitialisationData`）
- **复制来源**：`src/WebViewEditor.cpp` 的 `makeOptions()` 里 `withInitialisationData(bridge::Init::...)` 段
- **坑**：在 WebView 首次导航前预置 `version/port/volume/lang`，JS 经 `window.__JUCE__.initialisationData` 直接读，免等一次异步往返、避免竞态。键名取自 `BridgeApi.h` 的 `Init::` 命名空间。SCVB 换成自己的首帧字段（版本、通道上限、角色 input|output、lang、uiScale 等）。

### 7. 原生函数注册 + `BridgeApi.h` 唯一真源常量
- **复制来源**：注册 `src/WebViewEditor.cpp` 的 `makeOptions()` 里 `withNativeFunction(...)` 链；常量表 `src/BridgeApi.h`（`Event::` / `Fn::` / `timing::` / `Init::`）
- **坑**：事件名 / 函数名 / 键名在 C++（`BridgeApi.h`）、`web/bridge.js`、`BRIDGE_CONTRACT.md` **三处一致**；改契约走 `BRIDGE_CONTRACT.md` §五（patch/minor/major）。每个 `withNativeFunction` 都是 lambda 转发到私有 handler，返回值经 `complete(juce::var(...))` 走 Promise。SCVB 函数集会大得多（多轨快照 / 采集 / 分析 / 波形编辑等），**复用注册模式，函数集从零设计**。

### 8. 25Hz Timer diff-then-emit 节流
- **复制来源**：`src/WebViewEditor.cpp` 的 `timerCallback()`
- **坑**：meter 用 `>0.3dB` 阈值、state/audio 用「值变化即发」，逐类独立节流，避免消息风暴。末尾 `volume` 广播是**桥 #2**（经 WS 同步网页音量条），不是桥 #1。SCVB 事件类别更多，每类独立节流。

### 9. `mBridgeReady` 就绪门控
- **复制来源**：声明 `src/WebViewEditor.h` 的 `mBridgeReady`；置 true 在 `handleRequestInitialState()`；拦截在 `timerCallback()` 开头
- **坑**：前端 `DOMContentLoaded` 后主动 `requestInitialState` 才置 true，**之前所有 emit 一律跳过**，race-free 首帧。直接复用。

### 10. 缩放机制：固定设计盒 × zoom + setSize 同步 + 10 秒防呆
- **复制来源**：C++ `src/WebViewEditor.cpp` 的 `handleSetUiScale()`、`handleCommitUiScale()`、`kDesignW/kDesignH`、`src/BridgeApi.h` 的 `plugin::MinUiScale/MaxUiScale`；web `web/index.html` 的 `layoutForMode()`/`applyScale()`（固定设计盒 + `zoom`）与 `data-confirm` 防呆段
- **坑**：
  - C++ `setSize(DESIGN×scale)` 改编辑器窗口，web 侧卡片保持**固定 DESIGN 设计盒 + `zoom:scale`** 铺满，**不读 `innerWidth`/CSS 视口**（DPI 稳健）。
  - 历史坑：v1.2.5 用过 `(100/scale)%` 视口百分比，WebView2 原生 resize 时 CSS 视口不一定同步 → F>1 露右下黑边 + 内容裁切；v1.2.6 改回固定设计盒 × zoom。
  - `setUiScale` **只实时预览、不落盘**；`commitUiScale`（防呆「保持」后）才写全局默认——避免未确认的极端档位在关窗时污染新实例（10s revert 定时器随 WebView 销毁失效）。
  - 10 秒防呆：改档位弹确认，10s 内不点或点「取消」自动回退上一个已确认档位，误选大档位也不会卡死。

---

## §B web 前端（`web/`）

### 11. 双后端桥 `bridge.js`（探测 `window.__JUCE__`，否则 mock）
- **复制来源**：`web/bridge.js` 的 `DEFAULT_PORT` 常量与 `EVT` 事件名、`makeEmitter()`、`makeJuceBackend()`、`makeWsPreviewBackend()`、`createBridge` 工厂 + `readInit`
- **坑**：UI（`index.html`）只依赖 `createBridge()`，**不直接碰** `window.__JUCE__` 或 WebSocket；事件名/函数名严格对应 `BridgeApi.h`。JUCE 前端 helper（`web/js/juce/index.js`）用**动态 import** 延迟加载（`makeJuceBackend()` 内），仅插件内存在 `window.__JUCE__` 时才 import。SCVB 把此结构复制到 `web/shared/bridge.js`，mock 后端进 `web-preview/`。

### 12. 三语字典 + `applyI18n`
- **复制来源**：`web/i18n.js` 的 `T` 字典、`dict()`、`applyI18n()`
- **坑**：静态文案走 `data-t="key"` 标签 + `applyI18n` 全量刷新；动态文案（状态/声道/按钮/提示）由 `index.html` 调 `dict(lang)` 自行渲染；未知语言回落中文。SCVB 换自己的字典键，机制不变。

### 13. 本地字体 + 字体栈回落
- **复制来源**：`web/styles.css` 的 `@font-face` 块、`:root` 字体变量（`--ff-grotesk/--ff-sans/--ff-mono`）、`html, body` 满高禁滚动段（与 §14 同一段）
- **坑**：DAW 离线，**运行期无 Google Fonts / CDN**；子集 WOFF2 随插件打包（`CMakeLists.txt` 的 `juce_add_binary_data(SynchainBridgeWebAssets ...)` 里的四项 `web/fonts/*.woff2`）。CJK 走内嵌 `Noto Sans SC`（排在拉丁字体之后、系统字体之前），`font-display:swap` + `font-synthesis:none` 保证离线确定性渲染、不阻塞、不发糊。子集脚本与重新生成命令见 `web/fonts/README.md`。
- **四款字体的分工**：`Bridge Sans` = Source Sans 3 可变字体子集（wght 400–700），管词语和句子（正文、标签、小标、状态词、按钮、说明、标题）；`Bridge Mono` = DM Mono Medium（500）子集，只管数值和紧跟它的单位（`−6.0 dBFS`、`100.0 ms`、`48 kHz`、`25%`、刻度、端口、版本号）；`Space Grotesk`（600）管品牌名和大数字；中文落到 `Noto Sans SC`（子集外的字回退宿主系统的中文字体，见 `web/fonts/README.md`「字符集」与 `scripts/check-font-coverage.py` 的 `KNOWN_NOTO_GAPS`）。词和数字在同一个元素里时，**词条保持整句**（三种语言语序不同），由填数字的代码给数值包一层 `<span>`（`createElement` + `textContent`，不用 `innerHTML`），不要把词条拆成几段去拼。DM Mono 的小写 f 带下伸尾巴，词语漏留在等宽里一眼能看出来。
- **分工只在拉丁界面生效**：上面的字体角色（以及小标的字重 600、字距 0.025em、不全大写）写在 `web/styles.css`「字体角色」段，只对 `:lang(en)` / `:lang(fr)` 生效；中文界面维持改前的字体栈、字重与字距——小标、状态词、提示句仍是 `Bridge Mono` 加原字距，主按钮与声道结论词仍是 `Space Grotesk`（内容全是汉字，换栈看不出差别，反而会换掉决定行高的首选字体）。例外只有包数值的 `.vb-num` 与语言按钮，三种界面相同，并且都把中文界面的盒宽钉成改前的值（做法见各自注释）；底部版本号只在拉丁界面包 `.vb-num`，中文界面整个元素本来就是 `Bridge Mono`，仍写成改前那样的单个文本节点（`index.html` 的 `renderVersion()`）——浏览器给每个文本段的宽度分别向上取整到布局单位，多拆一段，部分缩放档位下盒宽就差 1/64px，带着同一行的兄弟元素横移。照搬时别把角色规则写成全局的，否则中文界面跟着变。
- **度量写进字体文件**：`Bridge Sans` / `Bridge Mono` 的垂直度量（hhea 与 OS/2 typo 的 ascender / descender / lineGap）由 `scripts/fetch_fonts.py` 写成上一代子集的 1025 / -275 / 0 并置 USE_TYPO_METRICS，`line-height: normal` 的行盒高度与基线才与改前一致；漏掉它，部分字号的行会差 1px（`scripts/check-font-names.py` 判据 6 守着）。别改用 CSS 的 `ascent-override` / `descent-override` / `line-gap-override`：较早的系统 WebKit 不认这三项，WKWebView 上会失效（见 `web/fonts/README.md`「垂直度量」）。SCVB 换字体时同理，先量旧字体的度量再写进新子集。
- **别写回内联 style**：`font-family`、字重、字距这些随角色变的属性只写在带 `:lang()` 的类规则里（`.vb-eyebrow` / `.vb-status-text` / `.vb-hint` / `.vb-version` / `.vb-headline` / `.vb-num` / `.vb-lang`）；写进元素的内联 `style` 会压过 `:lang()` 规则，拉丁界面就换不过去。中文小标各自的原字距用内联的 `--vb-track-zh` 变量给出。
- **缺字**：拉丁两款的字符集 = 可打印 ASCII + 法文排版字符（重音字母与连字、« » ‘ ’ “ ”、U+202F / U+00A0、– — … ° × · −）∪ 界面文案里出现的全部非汉字字符；改了词条后跑 `python scripts/check-font-coverage.py`（本地 gate 3b3），缺字就照 `web/fonts/README.md` 重新生成。法文问号、冒号前的窄不换行空格用 U+202F，两款都有字形（DM Mono 上游没有，生成时指向 U+00A0 的字形）。
- **命名**：拉丁正文/等宽两族以 `Bridge Sans` / `Bridge Mono` 分发——子集 = OFL 意义上的 Modified Version，§3 的保留字体名不许沿用（Source Sans 3 的保留字体名是 `Source`），故文件名、CSS family 与字体 `name` 表里呈现给用户的名字都与上游家族名不同；DM Mono 没有保留字体名，同样改名，让 CSS 族名不随上游变（来源、哈希与核验见 `THIRD-PARTY-NOTICES.md`，`scripts/check-font-names.py` 断言）。SCVB 复制时若子集同一上游家族，需自取一个不含保留字体名的分发名。

### 14. 视口锁死 + 玻璃拟态卡片
- **复制来源**：`web/index.html` 的 `#vst-root` 与 `data-card` 元素（含内联样式）、玻璃面板块；`web/styles.css` 的 `html, body` / `#vst-root` 段
- **坑**：`#vst-root` 用 `position:fixed; inset:0; overflow:hidden` 永不滚动/露白；卡片固定设计盒 + `zoom:F` 铺满（尺寸只用常量、不读视口，DPI 稳健）；内容列 `flex:1 + justify-content:space-between` 让各区块均匀铺满高度、页脚贴底，消除上下暗带。

### 15. 电平表 rAF 弹道
- **复制来源**：`web/index.html` 的 `buildMeters()`、`meterTick()`（内含 `requestAnimationFrame` 弹道）；`web/styles.css` 的设计说明注释
- **坑**：绿条 fast-follow + 白色 peak-hold 线，rAF 弹道驱动；按**真实声道数**动态建条（mono 1 条 / stereo 2 条）；停止态弹道复位归零（不再用 CSS 静息宽度）。SCVB 电平/响度曲线可在此模式上扩展。

### 16. 状态灯三态派生
- **复制来源**：语义 `BRIDGE_CONTRACT.md` §一 C++→JS 事件表的 `bridge.state` 行（`running + clients` 派生 online/waiting/offline）；渲染 `web/index.html` 的 `renderAll()`/`setRunning()`（写 `data-conn`/`data-run`）；样式 `web/styles.css` 的 `#vst-root[data-conn=...]` 段
- **坑**：状态灯反映**真实连接**（`clients==0` 时为 waiting 琥珀，让用户察觉链路已断），非仅服务启停。SCVB 组胶囊可复用「状态派生 + 数据来源标注」。

### 17. 缩放档位下拉 + 防呆确认 UI
- **复制来源**：`web/index.html` 的 `data-scale` 下拉与 `data-confirm` 弹层（含 `data-confirm-countdown` / `data-confirm-keep` / `data-confirm-cancel`）；`web/styles.css` 的 `[data-scale]` 段（收起态 + 展开列表）
- **坑**：改档位 → 立即应用 + 弹防呆确认（倒计时 + 保持/取消）；确认弹层是 `#vst-root` 的直接子元素（与卡片同级、不受卡片 `zoom` 影响），任意档位都居中可读。
- **展开列表 = base-select 渐进增强**：`@supports (appearance: base-select)` 里给 select 与 `::picker(select)` 同时设 `appearance: base-select`，选项列表改在页面内渲染，才能做成玻璃拟态（原生弹窗样式管不到）。
  - 弹层在 top layer，不被卡片 `overflow: hidden` 裁切；它又是 select 的伪元素、继承卡片的 `zoom`，所以随档位同比例缩放，`max-block-size` 按设计盒 px 写即可。
  - base-select 会改收起态的 UA 默认（flex、24px 最小宽高、自带 `::picker-icon` 箭头）：要逐项还原（`align-items: center`、`min-*-size: auto`、隐藏 `::picker-icon`），否则收起态变高、出现两个箭头。还原后宽度仍可能比原生窄约 1 px（原生按整像素取宽），肉眼不可辨。
  - 回退：不支持的引擎（旧版 WebView2，以及尚不支持该特性的 WKWebView）仍走原生弹窗，只给 `option` 设 `background-color` / `color`（Windows Chromium 的原生列表会尊重，macOS 原生菜单忽略）。是否增强只看 `@supports`，不按平台分支。
  - 键盘：base-select 下收起态按 ↑/↓ 是展开列表，不再像 Windows 原生下拉那样直接换档；列表内 ↑/↓ 移动、Enter 选定并触发 `change`、Esc 关闭。回退路径保持各平台原生行为。
  - 层级：选定即关闭弹层，之后才弹防呆确认，两者不会同时出现。确认期间鼠标被 `data-confirm` 遮罩挡住，点不到下拉；只有键盘能重新展开，这时弹层（top layer）盖在遮罩之上，与原生弹窗（系统窗口）一致。

---

## §C CMake 构建骨架（`CMakeLists.txt`）

> 本节一律按 **CMake 构造名**定位，不写行号：`CMakeLists.txt` 每加一个平台就整体移位（macOS 支持一次就把
> `project()` 之后的内容推下 12～48 行），而失准的行号引用不会自证失效——读者照着跳过去只会落在别的段落上。

### 18. 静态 CRT 在 `project()` 之前
- **复制来源**：`CMakeLists.txt` 开头、`project()` **之前**的那一段（`CMAKE_MSVC_RUNTIME_LIBRARY` + `CMAKE_CXX_STANDARD`）
- **坑**：`/MT` 必须写在 `project()` 之前，与 `x64-windows-static` triplet 和 WebView2 静态 loader 对齐；顺序颠倒 → LNK2038。

### 19. WebView2 NuGet 配置期自动拉取
- **复制来源**：`CMakeLists.txt` 的 `if(WIN32)` WebView2 块（`WEBVIEW2_VERSION` → `nuget install` → `JUCE_WEBVIEW2_PACKAGE_LOCATION`）
- **坑**：JUCE `NEEDS_WEBVIEW2` 只查找+链接、不下载；拉取到确定性目录 `build/packages` + `JUCE_WEBVIEW2_PACKAGE_LOCATION`，不依赖 `%USERPROFILE%`（CI 可复现）。

### 20. `juce_add_binary_data` 资源嵌入
- **复制来源**：`CMakeLists.txt` 的 `juce_add_binary_data(SynchainBridgeWebAssets SOURCES ...)` 整块
- **坑**：生成 `BinaryData::*` 静态库，resource provider 按 `originalFilenames` 反查原始文件名（见 §A 条目 5）。SCVB 只换 `SOURCES` 列表为自己的 web 资源文件名，并相应换 BinaryData 命名空间。

### 21. 编译宏组合
- **复制来源**：`CMakeLists.txt` 的 `# --- Compile Definitions ---` 段（`target_compile_definitions(... PUBLIC ...)` 加其后的 `if(WIN32)` 分支）
- **坑**：`JUCE_WEB_BROWSER=1` + `JUCE_USE_WIN_WEBVIEW2=1` + `JUCE_USE_WIN_WEBVIEW2_WITH_STATIC_LINKING=1` 三者必要且易漏；`juce_add_plugin` 还要 `NEEDS_WEBVIEW2 TRUE` 参数。

---

## §D 与 SCVB 01 §6.1 复用清单的映射

| 01 §6.1 机制 | 本清单条目 |
|---|---|
| WebView2 后端显式选择 | §A 2（`makeOptions()` 后端段） |
| user data folder 指向临时目录 | §A 3（`makeOptions()` 的 `withUserDataFolder`） |
| 运行时探测 + 5s 看门狗 + FallbackPanel | §A 4（`webView2RuntimeVersion()` / `timerCallback()` / `FallbackPanel`） |
| resource provider + MIME 映射 | §A 5（`provideResource()` / `mimeForExtension()`） |
| `withInitialisationData` 首帧 seed | §A 6（`makeOptions()` seed 段） |
| `withNativeFunction` 注册 + `BridgeApi.h` 真源 | §A 7（`makeOptions()` 注册链、`BridgeApi.h`） |
| 25Hz Timer diff-then-emit 节流 | §A 8（`timerCallback()`） |
| `mBridgeReady` 门控 | §A 9（`WebViewEditor.h` 的 `mBridgeReady`、`handleRequestInitialState()`） |
| 缩放：设计盒 + zoom + setSize + 10s 防呆 | §A 10（`handleSetUiScale()` / `handleCommitUiScale()`、`layoutForMode()` / `applyScale()`） |
| 双后端 bridge.js | §B 11（`web/bridge.js` 的 `createBridge`） |

> 另：`AudioMeter` 类（`src/AudioMeter.h/cpp`）是 dBFS 峰值+保持计算，SCVB 每轨电平/响度展示可复用或扩展（注意它只做瞬时 dBFS 峰值，不是 LUFS/RMS 响度）。
