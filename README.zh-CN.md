[English](README.md) | **简体中文**

[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue.svg)](LICENSE)
![Platform: Windows x64 VST3 + AAX (Beta) / macOS arm64 VST3 + AU](https://img.shields.io/badge/platform-Windows%20x64%20%C2%B7%20macOS%20arm64-lightgrey.svg)

# Synchain Bridge

> 让线上一起做音乐的人,在浏览器里直接听到你 DAW 里的声音。

<p align="center"><img src="docs/images/readme/bridge-panel-zh.webp" alt="Synchain Bridge 插件面板:在线,已连接 1 个浏览器,左右电平表都有信号" width="420"></p>
<p align="center"><sub>Synchain Bridge 1.6.2 的插件面板,已连上浏览器。画面是插件自己的界面加演示数据,不是在 DAW 里录的。</sub></p>

会议软件是为说话设计的。降噪、回声消除和自动增益能让人声更清楚,却会伤到音乐。Synchain Bridge 是一个音频插件,把 DAW 里某条音轨或总线的声音单独送进 [Synchain](https://www.synchain.cn/zh) Creative Space 的房间,不经过这些处理。

[官网](https://www.synchain.cn/zh/bridge) · [下载](https://www.synchain.cn/zh/download) · [Releases](https://github.com/synchain-oss/synchain-bridge/releases) · [快速上手](#怎么用)

**状态:** 现在能下载的是 v1.6.0,在 [Releases](https://github.com/synchain-oss/synchain-bridge/releases)。本页按 1.6.2 来写,这一版还没有发布。macOS 上的 Pro Tools 版在计划中,目前没有可下载的文件。

## 为什么用 Synchain Bridge

- **混音保持原样。** 插件只读取经过它的声音。面板上的音量只调送出去的那一份,DAW 里的声音不变。
- **音质。** 从插件到你的浏览器,声音不压缩。从浏览器到房间,用立体声 Opus,码率最高 510 kbps。
- **要设置的东西很少。** 插件直接连你的浏览器,用不着虚拟声卡。听的人不用装插件,用自己的 Synchain 账号在浏览器里进房间就能听。
- **工程里的时间对位不变。** 插件向 DAW 报告的附加延迟是零。
- **通没通,看面板就知道。** 一块面板显示有没有浏览器连上、连了几个、送出去的电平多大。界面有中文、英文和法文。
- **开源,只接受本机的连接。** 源码就在这个仓库,许可证是 GPL-3.0-or-later。插件只能从你自己的电脑上连接;网页当中,它只放行 Synchain 自己域名下的页面和本地页面。每个发布包都附 SHA-256 校验值。

## 怎么用

<p align="center"><img src="docs/images/readme/bridge-path-zh.webp" alt="示意图:装着插件的 DAW,你的浏览器,房间里的人,依次相连" width="100%"></p>
<p align="center"><sub>声音怎么走:插件把 DAW 的声音以未压缩的 PCM 送到你自己的浏览器,再以 Opus 送进房间。示意图;其中的插件面板是真实界面加演示数据。</sub></p>

1. 先[安装](#安装)插件,再在 DAW 的立体声音轨或总线上插入 **Synchain Bridge**,点「开始传输」。
2. 用 Chrome、Edge 或 Firefox 打开项目的 **Synchain Creative Space**。页面一般会自己找到插件。浏览器询问是否允许访问本设备上的应用时,选允许。
3. 打开「广播到房间」,房间里的人就能听到你的 DAW。

<p align="center"><img src="docs/images/readme/bridge-start-zh.gif" alt="动图:点「开始传输」后,面板从离线变成等待连接,再变成在线,电平开始跳动" width="420"></p>
<p align="center"><sub>点「开始传输」,插件等待浏览器连接,连上后电平开始跳动。画面是插件自己的界面加演示数据,不是在 DAW 里录的。</sub></p>

如果页面没有找到插件,把插件面板上显示的端口(默认 `9420`)填进页面上的「DAW 音频桥」卡片。声音只走一个方向:从你的 DAW 到房间。

## 平台与状态

| 格式 | 系统 | 状态 |
|---|---|---|
| VST3 | Windows 10 / 11,x64 | 自 v1.5.0 起在 Releases 提供 |
| VST3 和 Audio Unit | macOS 11 及以上,Apple Silicon | 自 v1.5.0 起在 Releases 提供;不签名、不公证 |
| AAX(Beta),用于 Pro Tools | Windows x64 | 自 v1.6.0 起在 Releases 提供 |
| AAX,用于 Pro Tools | macOS | 计划中,目前没有可下载的文件 |

另外还需要:

- 一个 Synchain 账号,并且是项目的管理员或成员。房间里的每个人都需要,听的人也一样;
- 用 Chrome、Edge 或 Firefox 打开 Synchain 页面;
- Windows 上要有 Microsoft Edge WebView2 Runtime,Windows 11 已经自带。

不支持:Intel Mac、在 Rosetta 下运行的宿主、Pro Tools 的 AudioSuite 和 multi-mono,以及 Pro Tools 离线 bounce 期间的推流。GarageBand 可能拒绝加载 AU,Safari 预计连不上。细节见下面两节「已知限制」。

**1.6.2 相对 v1.6.0 的变化:** 换了界面字体,补齐了内嵌字体里原先缺的汉字,修复了 Windows 上打开窗口时的白闪。本页的图片都是 1.6.2 的界面。完整记录见 [`CHANGELOG.md`](CHANGELOG.md)。

> **本仓库只有插件。** 房间属于 Synchain 网页应用,那是一项闭源的服务,不能用本仓库自己搭建。

## 安装

两个平台的预编译版都在 [GitHub Releases](https://github.com/synchain-oss/synchain-bridge/releases),均为 Release 构建并经 CI 验证(pluginval strictness 5;AU 另经 `auval`)。AAX 例外:pluginval 无法托管 AAX,CI 只做 bundle 结构与架构检查和打包冒烟,Pro Tools 里的验收靠手工:

| 平台 | 资产 | zip 内容 |
|---|---|---|
| Windows x64 | `SynchainBridge-VST3-vX.Y.Z-win64.zip` | `Synchain Bridge.vst3` |
| macOS arm64 | `SynchainBridge-VST3-AU-vX.Y.Z-macos-arm64.zip` | `Synchain Bridge.vst3` + `Synchain Bridge.component` |
| Windows x64(Pro Tools) | `SynchainBridge-AAX-vX.Y.Z-win64.zip` | `Synchain Bridge.aaxplugin`(PACE 签名,签名后手工上传到 Release) |

每个资产都附同名 `.sha256`。macOS 版**仅 Apple Silicon**,其中 VST3/AU zip **不签名不公证**。见 [macOS 已知限制](#macos-已知限制)、[Pro Tools (AAX) 已知限制](#pro-tools-aax-已知限制)与下面的解除隔离步骤。

Windows x64 的 AAX zip(Beta)自 v1.6.0 起提供,之后的版本沿用同一命名、换成各自的版本号(`SynchainBridge-AAX-vX.Y.Z-win64.zip`)。它由维护者在本机做 PACE 签名,再手工添加到 CI 建好的 Release 草稿上,所以可能比同一版本的 VST3/AU zip 晚出现。macOS arm64 的 AAX 在计划中,目前没有任何 Release 带这个文件。计划的文件名是 `SynchainBridge-AAX-vX.Y.Z-macos-arm64.zip`,会在 Mac 上做 PACE 签名,不公证。名字带 `*-UNSIGNED.zip` 的(CI artifact `aax-unsigned-win64` / `aax-unsigned-macos-arm64`)是签名流程的输入件,**不是发行版**,零售版 Pro Tools 不会加载。

插件用独立厂商码/插件码(`Snch` / `Snb1`),DAW 将其识别为独立插件。改这两个码会生成新的 VST3 唯一 ID(AU 身份同样变化),DAW 视为全新插件、旧工程会丢插件 —— **两个平台都绝对禁止改动**。AAX 用的是同一对码(作厂商 / 产品 ID),外加 AAX 标识 `com.synchain.bridge`(与 bundle id 同一字符串),同样不可改。

### Windows

构建产物(或解压后得到的)`Synchain Bridge.vst3` 是一个 **bundle 目录**(不是单文件),二选一安装:

- **系统目录(需管理员)**:把整个 `Synchain Bridge.vst3` 文件夹拷到 `C:\Program Files\Common Files\VST3\`。升级时先删除旧文件夹 —— `Copy-Item -Force` 会**合并**进已有 bundle,留下旧版本的文件:
  ```powershell
  Remove-Item "C:\Program Files\Common Files\VST3\Synchain Bridge.vst3" -Recurse -Force -ErrorAction SilentlyContinue
  Copy-Item "<产物路径>\Synchain Bridge.vst3" "C:\Program Files\Common Files\VST3\" -Recurse -Force
  ```
- **免管理员**:把 `.vst3` 放任意目录,在 DAW 里把该目录加为 VST3 扫描路径后重扫(Reaper:选项 → 偏好 → 插件/VST → 添加路径 → 重新扫描)。

### macOS

产物有两份:`Synchain Bridge.vst3` 与 `Synchain Bridge.component`(AU),都是 **bundle 目录**。装进磁盘根目录下 `/Library` 里的系统插件目录,不是家目录下的 `~/Library`;这两个目录属 root,所以命令都要加 `sudo`。用 `ditto` 而不是 `cp -r`,以原样保留符号链接与扩展属性;并且**先删掉上一版**再拷 —— `ditto` 对已存在的目标目录是**合并**语义,上一版里被删掉的文件(改过名的字体、旧 helper 等)会留在新 bundle 里:

```bash
sudo rm -rf /Library/Audio/Plug-Ins/VST3/"Synchain Bridge.vst3" \
            /Library/Audio/Plug-Ins/Components/"Synchain Bridge.component"
sudo ditto "<产物路径>/Synchain Bridge.vst3"      /Library/Audio/Plug-Ins/VST3/"Synchain Bridge.vst3"
sudo ditto "<产物路径>/Synchain Bridge.component" /Library/Audio/Plug-Ins/Components/"Synchain Bridge.component"
killall -9 AudioComponentRegistrar   # 清掉 AU 组件缓存,否则 DAW 扫到的仍是旧副本
```

macOS 版本**不签名、不公证**(v1)。自己构建出来的 bundle 不带 quarantine 属性;从 Releases(或浏览器、AirDrop)下载来的 zip 会带上 quarantine,系统直接拒绝加载,需解除一次隔离:

```bash
sudo xattr -dr com.apple.quarantine /Library/Audio/Plug-Ins/VST3/"Synchain Bridge.vst3"
sudo xattr -dr com.apple.quarantine /Library/Audio/Plug-Ins/Components/"Synchain Bridge.component"
```

### Pro Tools (AAX)

Pro Tools 只扫描系统目录下这一个位置(没有用户级目录),安装需要管理员权限。先退出 Pro Tools。`.aaxplugin` 是 **bundle 目录**;先删旧版再拷,因为覆盖拷贝到已有 bundle 是**合并**语义。每个 AAX zip 里的 `INSTALL-AAX.txt` 写的是同一组命令。

Windows(管理员 PowerShell;`$env:CommonProgramW6432` 是 64 位的 Common Files 目录,通常为 `C:\Program Files\Common Files`):

```powershell
Remove-Item "$env:CommonProgramW6432\Avid\Audio\Plug-Ins\Synchain Bridge.aaxplugin" -Recurse -Force -ErrorAction SilentlyContinue
Copy-Item "<产物路径>\Synchain Bridge.aaxplugin" "$env:CommonProgramW6432\Avid\Audio\Plug-Ins\" -Recurse -Force
```

macOS(Apple Silicon)。目前没有任何 Release 带 macOS 的 AAX 文件,所以这组命令现在只适用于你自己构建的 bundle,它只能被 Pro Tools Developer 加载。用 `ditto` 而不是 `cp -r`,符号链接与可执行位才保得住:

```bash
sudo rm -rf "/Library/Application Support/Avid/Audio/Plug-Ins/Synchain Bridge.aaxplugin"
sudo ditto "<产物路径>/Synchain Bridge.aaxplugin" "/Library/Application Support/Avid/Audio/Plug-Ins/Synchain Bridge.aaxplugin"
sudo xattr -dr com.apple.quarantine "/Library/Application Support/Avid/Audio/Plug-Ins/Synchain Bridge.aaxplugin"
```

重启 Pro Tools,在插入点里按名称 **Synchain Bridge** 查找。插件的 AAX 类别登记为「None」,菜单按类别组织时可能出现在 *Other* 而不是某个分类组下。签名后的 bundle 不能改动 —— 改其中任何文件都会让签名失效 —— 请始终整体复制整个文件夹。

## macOS 已知限制

- **仅 arm64(Apple Silicon)**。产物没有 x86_64 slice,Intel Mac 不支持;并且在 Apple Silicon 上给 DAW 勾**「使用 Rosetta 打开」也加载不了** —— Rosetta(x86_64)宿主装不下 arm64 插件。请以原生 arm64 方式启动 DAW。这条最容易被误判成「插件坏了」。
- **GarageBand 可能拒载 AU**。GarageBand 只加载申报了 sandbox-safe 的 AU。本插件要监听本地 socket 并托管 WebView,两者在 AU sandbox 里都会被拒,故不作此申报。请用 Logic / Reaper / Live 等能加载非沙箱 AU 的宿主。
- **Safari 预计连不上桥(尚未在真机验证)**。网页走 https,桥 #2 是明文 `ws://127.0.0.1`;与 Chromium 不同,Safari 未知会给回环开 mixed content 豁免,握手预计在到达插件之前就被拦掉。mac 上建议用 Chrome / Edge / Firefox 打开 Creative Space —— 但这些浏览器首次也可能弹**本地网络访问**授权提示。以上两点均由浏览器行为推断、非本仓实测;若你实测过,欢迎开 issue 反馈结果。

## Pro Tools (AAX) 已知限制

下面涉及 macOS 的几条,说的是计划中的 macOS AAX 版。目前没有任何 Release 带这个文件。

- **只支持 mono / stereo 的 insert**(mono→mono、stereo→stereo)。没有 AudioSuite 版本,也没有 multi-mono 形态。
- **离线渲染不推流。** Pro Tools 以快于实时的速度渲染时(离线 bounce、Track Commit、Freeze),音频原样直通,不计量、不推流。在 v1.6.0 和 1.6.2 里,渲染期间插件界面和浏览器里的电平表会停在最后一次读数;`dev` 分支上已改为渲染开始时归到静音。渲染结束后实时推流恢复。只对 AAX 版生效,VST3 / AU 行为不变。
- **Dynamic Plug-in Processing 可能暂停推流。** 没有音频送进插件时(例如轨道静音或无声),Pro Tools 可能停止调用插件,推流会暂停,直到音频重新流过。
- **延迟读数口径。** JUCE 的 AAX 封装恒以 AAX 的最大块大小 1024 采样初始化插件,所以面板上的缓冲 / 延迟读数按 1024 采样计(48 kHz 约 21.3 ms),不是你硬件缓冲的大小。
- **Windows:把插件窗拖到缩放不同的显示器后,需要关掉重开。** 窗口尺寸只在打开时按所在显示器的缩放算一次;拖到缩放比例不同的另一块显示器后不会重算,在那块屏上关掉插件窗再打开即可。
- **使用电脑自带声卡时,本机浏览器可能没有声音。** Pro Tools 使用电脑自带声卡时会独占该设备,同一台电脑上的浏览器可能无法播放声音。这不影响向房间推流,其他参与者照常能听到。需要在本机浏览器里监听时,建议改用独立声卡,或把浏览器的输出设成另一个设备。
- **签名。** 发行版 AAX 带维护者的 PACE 签名,这是零售版 Pro Tools 的要求。Windows 侧的代码签名证书是自签名的,「属性 → 数字签名」里会显示不受信任的签名者,属预期。macOS 侧的代码签名用的是自签名身份(没有 Apple Developer ID),且**未经公证**,所以上面的 `sudo xattr` 步骤不能省。
- **仅 Apple Silicon,且 Pro Tools 须原生运行。** macOS 的 AAX 只有 arm64 slice,Pro Tools 必须原生运行,不能走 Rosetta。
- **未签名件**(自己构建的,或 `*-UNSIGNED.zip`)只能被 Pro Tools Developer 加载。
- **诊断日志。** 插件按事件写以 `SynchainBridge:` 开头的诊断行;在 Pro Tools 里最有用的是:编辑器打开、缩放尺寸被宿主拒绝、音频设置变化(这三类只在插件窗口开着时出现)和宿主 non-realtime 状态切换。Windows 上用 Sysinternals DebugView(开 Capture Win32)按该前缀过滤查看;macOS 上这些行写到 Pro Tools 的标准错误输出,需要从「终端」启动 Pro Tools 才看得到。

## 技术概览

Synchain Bridge 是一个**音频插件**:Windows / macOS 出 VST3,macOS 另出 Audio Unit(AU),另有面向 Avid Pro Tools 的 AAX(Beta;Windows x64 自 v1.6.0 起提供,macOS arm64 版在计划中)。它采集 DAW 里的一路立体声总线,以未压缩的 PCM 经本地 WebSocket 送到你自己浏览器里的 Synchain 页面,再由浏览器编码成 Opus 发布到房间:

```
DAW → Synchain Bridge (PCM float32) → WebSocket(127.0.0.1) → 浏览器 → AudioWorklet → LiveKit Opus 编码 → 服务器
```

- **逐块发送**:用 DAW 给的缓冲块大小,插件不额外累积,每块即发。
- **透明穿透**:不改动经过 DAW 轨道的声音;主控音量 0–200% 只作用于推流副本。
- **电平表**:L/R 峰值电平(dBFS),量的是推流后的电平,带峰值保持。
- **尽力投递**:浏览器卡住时会丢帧,不阻塞 DAW 的音频线程。
- **本地端口**:默认 `9420`,可编辑。被占用时插件依次尝试 9420–9429,并显示实际使用的端口。
- **进房间**:立体声 Opus,默认最高 510 kbps,可在网页端 192–510 kbps 之间调整。

### 两条桥(架构)

| | 桥 #1:编辑器内 WebView ↔ C++ | 桥 #2:VstBridgeServer ↔ 浏览器 |
|---|---|---|
| 作用 | 驱动插件窗口 UI(本地进程内) | 把 DAW 音频推流给浏览器客户端 |
| 传输 | JUCE 原生集成(`window.__JUCE__`) | 本地 WebSocket(ixwebsocket,`127.0.0.1`) |
| 数据 | processor 原子量(电平/状态,不走 WebSocket) | PCM 二进制帧 + JSON |
| 契约方 | `WebViewEditor.cpp` ↔ `web/bridge.js` | `VstBridgeServer.cpp` ↔ Synchain 网页应用(闭源) |

wire 协议契约见 [`BRIDGE_CONTRACT.md`](BRIDGE_CONTRACT.md)。

### 插件窗口

窗口是一个 WebView 页面(JUCE 8 WebView;Windows 走 WebView2,macOS 走 WKWebView),提供:

- 语言切换(中 / EN / FR),选择会持久化
- 状态胶囊,有三种状态(离线 / 等待连接 / 在线),旁边是已连接的客户端数
- L/R 立体声电平表(dBFS),带峰值保持
- 采样率 / 声道 / 缓冲延迟。缓冲延迟是一个音频块的时长,不是声音到听众那里的延迟
- 本地端口(可编辑,默认 `9420`)
- 主控音量滑块 0–200%(只影响推流)
- 「开始传输」/「停止传输」按钮
- 界面缩放 33%–300%;底部显示版本号

## 从源码构建

### 构建要求

两个平台共同:

- **CMake** ≥ 3.22
- **JUCE 8.0.8** — https://github.com/juce-framework/JUCE

Windows:

- **Windows x64** + **Visual Studio 2022**(「使用 C++ 的桌面开发」,MSVC v143 + Windows SDK);VS2019 BuildTools(v142)亦可。
- **vcpkg**(已 bootstrap 的克隆即可;ixwebsocket 由仓库根 `vcpkg.json` manifest 钉死并在配置期自动安装,无需手工 `vcpkg install`)
- **NuGet CLI**(`nuget.exe` 在 PATH;CMake 配置期自动拉 `Microsoft.Web.WebView2`)
- **Microsoft Edge WebView2 Runtime**(Windows 11 已内置;Win10 若无则装 Evergreen)

macOS:

- **macOS 11.0+(Big Sur)、Apple Silicon —— 仅 arm64**,需 **Xcode Command Line Tools**(`xcode-select --install`)。
- **Ninja**(可选;`brew install ninja` —— 文档里的命令以 Ninja 为例,用 Xcode 或 Makefile 生成器同样能出产物)。
- 无需 vcpkg / NuGet / WebView2:ixwebsocket 由 CMake 在配置期按钉死的 40 位 commit SHA(= 上游 tag v12.0.1)自动拉取,UI 用系统 WKWebView。

### Windows

```powershell
# 一次性准备(不需要 `vcpkg install`:vcpkg.json 是 manifest,见下)
git clone https://github.com/microsoft/vcpkg C:\dev\vcpkg
C:\dev\vcpkg\bootstrap-vcpkg.bat
git clone --depth 1 --branch 8.0.8 https://github.com/juce-framework/JUCE C:\dev\JUCE

# 配置 + 构建(在仓库根目录)
cmake -S . -B build -G "Visual Studio 17 2022" -A x64 `
  -DJUCE_PATH="C:/dev/JUCE" `
  -DCMAKE_TOOLCHAIN_FILE="C:/dev/vcpkg/scripts/buildsystems/vcpkg.cmake" `
  -DVCPKG_TARGET_TRIPLET=x64-windows-static
cmake --build build --config Release
# 产物: build/SynchainBridgeVST_artefacts/Release/VST3/Synchain Bridge.vst3
```

配置期 vcpkg toolchain 会读仓库根的 `vcpkg.json`(manifest 模式),把 `ixwebsocket` 12.0.1 —— 由 `builtin-baseline`(microsoft/vcpkg 的 40 位 commit)加一条 `overrides` 钉死 —— 装进 `build/vcpkg_installed`;首次配置会编译,之后走 vcpkg 二进制缓存。CMake 同时用 `nuget` 把 `Microsoft.Web.WebView2` 拉到 `build/packages` 并链接静态 loader,无需手动装 SDK。

CI(`.github/workflows/ci.yml`,job `build-and-validate`,`windows-2022`):clone JUCE 8.0.8(`actions/cache` 命中即跳过)→ 装 WebView2 Evergreen Runtime → CMake 配置(vcpkg 按 manifest 装 ixwebsocket,二进制缓存经 `actions/cache` 复用,随后断言装进来的版本 == `vcpkg.json`;拉 WebView2 NuGet)→ 构建 → pluginval `--skip-gui-tests`(strictness 5)。缓存只是加速,miss 时照常 clone / 编译。含 Editor 的全量 strictness-5 在真实 Windows 11 本地验证 —— 无桌面的 Server runner 无法托管 WebView2 编辑器。

### macOS

```bash
git clone --depth 1 --branch "$(tr -d '[:space:]' < .juce-version)" https://github.com/juce-framework/JUCE.git ~/dev/JUCE
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DJUCE_PATH="$HOME/dev/JUCE"
cmake --build build --parallel
# 产物: build/SynchainBridgeVST_artefacts/Release/{VST3,AU}/
```

无需 vcpkg / NuGet / WebView2 —— ixwebsocket 由 CMake 在配置期按钉死的 commit SHA(= 上游 tag v12.0.1)拉取,UI 用系统 WKWebView;目标架构 arm64,部署目标 macOS 11.0。完整指南(含 `auval` / pluginval 验收)见 [`docs/build-macos.md`](docs/build-macos.md)。

CI(`.github/workflows/ci.yml`,job `build-and-validate-macos`,`macos-15`):从 `actions/cache` 恢复 JUCE 与钉死的 ixwebsocket 源码(miss 即 clone,并断言 checkout == 钉的 SHA)→ 构建两种格式 → 断言产物为 arm64 单架构 → 对 VST3 跑 pluginval `--skip-gui-tests`(strictness 5)、对 AU 跑 `auval` → `ditto` 打 zip 传 artifact。含 GUI 的 pluginval、以及对 AU 的 pluginval 仍是本地门禁。

### AAX (Pro Tools)

AAX SDK(2.8.0)随 JUCE 8.0.8 自带,无需另外下载:按上面的流程配置 + 构建时,两个平台都会一并产出 AAX 目标(CMake 选项 `SYNCHAIN_BRIDGE_AAX`,默认 ON;只要 VST3 / AU 时传 `-DSYNCHAIN_BRIDGE_AAX=OFF`)。

```
build/SynchainBridgeVST_artefacts/Release/AAX/Synchain Bridge.aaxplugin
```

从源码构建出来的是**未签名**件:只有 Pro Tools Developer 能加载,外部贡献者能走到的就是这一步。Windows 上 `pwsh scripts/build.ps1 -InstallAax`(管理员 PowerShell)会构建并复制进 Pro Tools 插件目录。打包用 `pwsh scripts/package-aax.ps1 -Mode Unsigned`(Windows)或 `bash scripts/package-aax-macos.sh --mode unsigned`(macOS),得到 `*-UNSIGNED.zip`。签名需要维护者的 PACE 凭据,在本机手工完成,见 [`docs/release.md` 第 7 节](docs/release.md#7-aaxpro-tools本机签名--手工上传)。分平台细节:[`docs/build-windows.md`](docs/build-windows.md#aaxpro-tools)、[`docs/build-macos.md`](docs/build-macos.md#aaxpro-tools)。

CI 在两个平台都会构建 AAX 目标;打包脚本在打包冒烟里检查 bundle 结构与架构(Windows 为 x64 PE,macOS 为 arm64 单架构),并做反向断言(签名模式必须拒收未签名 bundle),push 与手动(`workflow_dispatch`)运行时未签名 zip 以 `aax-unsigned-win64` / `aax-unsigned-macos-arm64` artifact 上传(PR 运行构建的是合并提交,只做冒烟、不出件)。CI 不对 AAX 跑 pluginval。本地在 Windows 上用 `pwsh scripts/gates.ps1 -IncludeAax` 加跑 AAX 结构与打包 gate。

### 不装 DAW 预览界面

`web-preview/` 里有一个可以独立运行的 mock server,对应桥 #2。有了它,不用编译、不装 DAW,也能在浏览器里打开插件界面:

```bash
cd web-preview && npm install
npm run mock          # 起 ws://localhost:9420 的 mock 插件(发二进制 PCM 帧)
npm run serve         # 用 http 托管 ../web(不能用 file://,ES module 会被 CORS 拦截)
```

## 文档

- [`BRIDGE_CONTRACT.md`](BRIDGE_CONTRACT.md) — wire 协议(桥 #1 + 桥 #2),冻结契约。
- [`docs/DAW_TEST_GUIDE.md`](docs/DAW_TEST_GUIDE.md) — DAW 端到端实测指南(Windows;Pro Tools 一节两个平台都适用)。
- [`THIRD-PARTY-NOTICES.md`](THIRD-PARTY-NOTICES.md) — 第三方许可证声明。
- [`CHANGELOG.md`](CHANGELOG.md) — 版本历史。
- [`docs/build-windows.md`](docs/build-windows.md) — Windows 源码构建（依赖、配置、坑、AAX）。
- [`docs/build-macos.md`](docs/build-macos.md) — macOS 源码构建（arm64、VST3 + AU + AAX、安装、`auval` / pluginval）。
- [`docs/release.md`](docs/release.md) — 发布 runbook（改版本号 → `dev` → `prod` → 在 `prod` 上打 tag → `release.yml`；AAX 签名与手工上传见 §7）。
- [`docs/web-client.md`](docs/web-client.md) — 浏览器侧客户端在哪与耦合点。
- [`docs/webview-ui-pattern.md`](docs/webview-ui-pattern.md) — 如何复刻这套 WebView UI（复制清单 + 坑）。

## 贡献

见 [`CONTRIBUTING.md`](CONTRIBUTING.md)(DCO、分支模型、本地 gates)。所有贡献者须遵守 [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md)。安全问题请按 [`SECURITY.md`](SECURITY.md) 私下上报,勿公开开 issue。

## 许可证

Synchain Bridge 以 **GNU General Public License v3.0 or later** 发布([`LICENSE`](LICENSE))。

它构建于 **JUCE Framework**(AGPLv3 与商业双授权 —— 本项目使用 AGPLv3 选项,[JUCE LICENSE.md](https://github.com/juce-framework/JUCE/blob/master/LICENSE.md))。

VST 是 Steinberg Media Technologies GmbH 的商标。**VST3 SDK** 自 2025 年 11 月起按 MIT 许可证分发。

AAX 构建额外包含 **Avid AAX SDK 2.8.0**(随 JUCE 8.0.8)。该 SDK 按 Avid 商业许可或 GPL v3 提供,本项目取 GPL v3 选项,故 AAX 二进制整体按 GPL 第 3 版分发(详见 [`THIRD-PARTY-NOTICES.md`](THIRD-PARTY-NOTICES.md))。

Avid、Pro Tools 与 AAX 是 Avid Technology, Inc. 的商标或注册商标;PACE 与 iLok 是 PACE Anti-Piracy, Inc. 的商标。Synchain Bridge 是独立项目,与 Avid 无隶属、赞助或背书关系。

每个发布二进制对应的完整源码均在本仓库公开可得。

## Synchain 的其他项目

Synchain 是一站式音乐与音频制作协作平台,在浏览器里运行:[www.synchain.cn](https://www.synchain.cn/zh)。两个相关的开源项目:

- [SCVB](https://github.com/synchain-oss/scvb):Synchain Vocal Balancer,多轨人声的自动声像与音量平衡。
- [Synchain CLI](https://github.com/synchain-oss/synchain-cli):在终端里管理 Synchain 项目。
