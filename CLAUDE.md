# CLAUDE.md —— Synchain Bridge 协作规范

> 本文件是协作 agent 与外部贡献者的常驻法条。§0 安全铁律五条三仓逐字相同(真源 = 12 §2.1 / 06 §8.4)。

## 0. 基本约定

- 沟通语言:内部沟通用中文;面向外部贡献者的 issue/PR 回复用对方使用的语言。
- Git 提交身份:`DLsnows <noreply@synchain.ca>`(D8:转 org 后继续用 DLsnows 操作,身份不变)。**本仓一律用
  noreply 地址提交**,不得把个人邮箱写进 commit 或任何入库文档;GitHub 账号侧同时开启
  *Keep my email address private* 与 *Block command line pushes that expose my email*。
- 项目一句话:JUCE 8 + WebView2(macOS 为 WKWebView)的 VST3 / AU / AAX 插件,经本地 WebSocket(默认端口 9420)推流 DAW 音频;接收端是闭源的 Synchain 网页应用。
- 签名证书/公证凭据:VST3 / AU **不签名**(U13)。**AAX 例外**:由维护者在本机用 PACE wraptool 签名,CI 零 secret、只产出 `-UNSIGNED` 件;签名凭据(pfx/p12、口令、PACE 账号、wcguid)绝不入库、不进 CI、不进 artifact、不写进日志。

### §0 安全铁律

1. 任何 key/token 绝不明文入库,包括测试用的假 key(secret scanning push protection 会直接拒推)。
2. workflow 里引用 secret 只能用 `${{ secrets.X }}`;禁止 echo 到日志、禁止写进 artifact。
3. 新增第三方 action 必须 pin 到 40 位 commit SHA(注释写版本号便于 dependabot 升级);`@v2` / `@main` 这类可变 ref 一律不接受,org 白名单里的 `owner/repo@*` 通配不构成防护。
4. 【J20 安全禁令,ADR-011 v1 新增安全条款】任何 workflow 一律不得使用 `pull_request_target`。这不是"不推荐"、不是"审计过就能用"——本项目不接受逐版本审计作为豁免理由。fork PR 的 AI 审查只走方案 D(维护者 `/review` 显式触发,实现 = `.github/workflows/review-dispatch.yml`)或方案 C(workflow_run 两阶段,全程不 checkout PR 代码);其余情况 fork PR 只跑无 secrets 的构建/测试(J31)。机器检查:`grep -r pull_request_target .github/workflows` 零命中。
5. 所有消费仓库外部文本的自动化(review bot、release notes 生成等)的 prompt 末尾必须带「不可信数据声明」(06 §3.4 固定结尾)。

## 1. 分支模型与工作流程

- 默认主干 = `dev`;发布分支 = `prod`(不设 stage)。
- 每个功能从最新的 `dev` 新开一条主支线 `feature/<name>`;几个功能可以同时各有一条,不设长期共用的主支线。子支线 `feat/<slug>` 从所属的 `feature/<name>` 拉出,做完提 PR 合回同一条。不属于某条主支线的改动,`feat/<slug>` 可以直接从 `dev` 拉出、提 PR 到 `dev`。
- 晋升链:`feat/*` →(子 PR)`feature/*` → `dev` → `prod`。`prod` 只收本仓 `dev` 的 PR(`branch-gate` 强制,对 fork / 机器人 PR 同样适用),用 merge commit 合并;正式 tag `vX.Y.Z` 只打在 `prod` 的合并提交上(§9、`docs/release.md` §5)。
- same-repo 只收 `feat/*` / `feature/*`(以及 `dependabot/*`)到 `dev`;子 PR(base = `feature/*`)只跑 review bot `claude-review` 与 `pr-agent-claude`(`pr-agent` 只在 PR → `dev` 运行;`deepseek-review` 只能手动触发),不跑完整 CI(D2)。
- **fork PR 门禁政策(J31/J41,唯一政策)**：
  - fork → **任意分支名**(不要用 `dev`/`stage`/`prod`/`feature/v1`/`feature/extraction`)→ PR 到 `dev`;
  - `branch-gate` 对到 `dev` 的 fork PR **不 exit 1**,只校验 head 分支名不在上述长期分支名集合(防同名伪装晋升),不强制 `feat/*` 命名;fork 开到 `prod` 的 PR 一律 exit 1(`prod` 只收本仓 `dev`);
  - fork PR 只跑无 secrets 的构建/测试(`build-and-validate` / `build-and-validate-macos` / `clang-format` / `branch-gate` / `compliance`);四个 review bot 因 `head.repo.full_name == base.repo.full_name` 条件一律不自动跑;
  - `source/external` label 由**维护者手工添加**(fork PR 的 `GITHUB_TOKEN` 只读,workflow 内加不了标签,不要用 `pull_request_target` 绕);
  - fork PR 唯一的 AI 审查通道 = 维护者评论 `/review` 显式触发(方案 D,`.github/workflows/review-dispatch.yml`)。
- commit 规范:`type(scope): 中文描述`,全部 `git commit -s`(Signed-off-by)。

## 2. 提 PR 前的本地 Gates

- 一律经 `pwsh scripts/gates.ps1`(06 §5.1 的 gate 结构,单 bundle;含 vcpkg `ixwebsocket` 预检、configure 后的 vcpkg 安装版本断言(`scripts/assert-vcpkg-installed.ps1`,与 CI 同一份)、ixwebsocket 两平台版本一致性(`vcpkg.json` override ↔ `CMakeLists.txt` `IXWEBSOCKET_TAG` 注释,与 `compliance` 同参)与默认端口 9420 一致性检查:`src/BridgeApi.h` ↔ `web/bridge.js` ↔ `web-preview/mock-server.mjs`)。AAX 相关:`-IncludeAax`(默认关)在 selftest 之后、pluginval 之前加跑 AAX bundle 结构(5c)/ 打包冒烟(5d,`scripts/package-aax.ps1` Unsigned + Signed 反向断言)/ AAX Validator(5e)三道 gate;`-AaxValidatorPath <仓库外路径>` 接入可选的 AAX Validator(Avid 评估工具,不入库;给了路径即隐含 `-IncludeAax`;调用方式标 `TODO-AAXVAL`,未实测前 5e 恒 SKIP,绝不假绿);只读 gate 3h「签名材料 / Avid 评估工具不入库」默认恒跑。本机安装 AAX 用 `scripts/build.ps1 -InstallAax`(管理员)。
- 并行 agent 必须各用独立 git worktree 与 `-BuildDir`;GUI pluginval 全局串行。
- **子 PR 不触发完整 CI 是设计,不是缺陷;不要为了让它跑 CI 去改 workflow 触发规则。**

## 3. 评审规则

- 处理完所有 comment,不止 bot 的(D2);合并前自己确认所有 thread 都已 Resolve(`feature/*` 没有分支保护,GitHub 不会拦)。
- 子 PR(`feat/*` → `feature/<name>`):§2 本地 gates 全过(结果写进 PR)、评论全部处理完、review 干净后可以合入,AI agent 也可以合(仅限本仓分支;fork PR 由维护者合)。review 干净 = `claude-review` 在最新提交上成功跑完,且所有评审意见(含 `pr-agent-claude` 的)都已处理。合入后确认主支线上 push 触发的 `ci` / `format` / `compliance` 为绿,红了先修,再合下一个。
- 合入 `dev`、`dev` → `prod`、打 tag、改仓库设置,只由维护者做。
- squash 合并时,提交正文要保留原提交的 `Signed-off-by:` 行:GitHub 不会自动加,用 `gh pr merge` 时自己写进 `--body`,否则之后进 `dev` 或 `prod` 的 PR 会被 `branch-gate` 的 DCO 检查拦下。merge commit 免检,但它带进来的每个提交仍要有。

## 4. 各 Workflow 触发范围一览

- `ci`(job `build-and-validate` = windows-2022;job `build-and-validate-macos` = macos-15,VST3 + AU + AAX,arm64-only;两个 job 都会经 AAX 打包脚本做 bundle 结构 / 架构断言和打包冒烟(含 Signed 模式拒收未签名 bundle 的反向断言),并在 push / workflow_dispatch 时上传未签名的 `aax-unsigned-win64` / `aax-unsigned-macos-arm64` artifact,pull_request 构建的是合并提交、不出件)/ `format`(job `clang-format`):`pull_request → dev` + `push → dev, 'feature/**'`。
- `branch-gate`:`pull_request → dev, prod`(没有 push 触发)。base = `prod` 时只放行本仓的 `dev`,DCO 与冻结契约守卫照常跑;`dev` → `prod` 的 PR 上不跑 `ci` / `format` / `compliance`(这批提交合入 `dev` 时已验过,tag 触发的 `release` 会再完整构建一次)。
- `compliance`(gitleaks + reuse lint + 纯逻辑自测 + 版本镜像一致性 `scripts/check-version-mirrors.mjs` 等):与 `ci` / `format` 同触发面,无 secrets,fork PR 同样跑。
- **四个 review bot 现在都是薄调用方**:`claude-review.yml` / `deepseek-review.yml` / `pr-agent.yml` / `pr-agent-claude.yml` 只保留本仓专属部分(前两者的 `focus` + `extra_prompt`,`claude-review.yml` 的 `model`,后两者的 `ignore_globs`(两份保持一致)、`persistent_comments: false`(两路都每次推送发新评论)与 `review_labels: false`(两路都不打标签)),真正的 workflow 在 `Synchain-oss/ci-workflows`(中央可复用 workflow),按 **commit SHA** 引用(行尾注释 `# v2.2.0`;§0 铁律第 3 条不放行 `@v1` 这类可变 ref),升级中央版本 = 四处一起改 SHA。除 `claude-review` 的模型由调用方的 `model` 指定(现为 Opus 5.6)外,模型、工具边界、符号链接拒审、diff 预取、draft / fork / dependabot 与晋升 PR(`dev` → `prod`)跳过、并发组与超时都在中央。secret 由调用方逐个显式传入,只传该 workflow 用到的那一个(最小权限,不用 `secrets: inherit`)。
- `claude-review`:所有 base 分支(`dev` → `prod` 的晋升 PR 除外)、仅 same-repo(J31);`pr-agent`:仅 `pull_request → dev`、仅 same-repo(调用方触发器 `branches: [dev]`);`pr-agent-claude`:维护者决定加的第二路 pr-agent,Claude Haiku 5.5(`reasoning_effort: xhigh`)与 `pr-agent` 的 DeepSeek 交叉验证,所有 base 分支(`dev` → `prod` 的晋升 PR 除外)、仅 same-repo,触发器不写 `branches:`,`describe` / `review_labels` / `persistent_comments` 都关(不改 PR 正文、不打标签、每次推送发新评论;`pr-agent.yml` 也设了 `review_labels: false` 与 `persistent_comments: false`,持久模式会改最新一条带 pr-agent 标记的评论,不管是哪一路写的,所以两路互不覆盖),按量计费、只评论、不进合并判据;`deepseek-review` **只剩 `workflow_dispatch` 手动触发**,不会自动跑,且保持 disable(`gh workflow disable`,按 workflow 文件路径对全部分支生效)。应急时:`gh workflow enable deepseek-review.yml` → Actions → DeepSeek PR Review → Run workflow → 填 PR 号(审查结论发成一条 PR 评论,问题写 `文件:行号`)→ 用完 `gh workflow disable deepseek-review.yml`。检查名变为调用方 job id + ` / ` + 中央 job id:`pr-agent / pr-agent`、`pr-agent-claude / pr-agent`、`claude-pr-review / review`、`deepseek-pr-review / review`(本仓目前没有把它们列为必需检查)。
- `release`:push tags `v*` 触发草稿 Release,四段式 `gate`(版本一致性 + 正式 tag 必须在 `prod` 上,ubuntu-latest)→ `release`(windows-2022)∥ `release-macos`(macos-15)→ `publish`(ubuntu-latest,复验 sha256 后建 draft;tag 带 `-<后缀>` 时 draft 标 prerelease、`make_latest: false`)。workflow 级 `contents: read`,`contents: write` 只授给 `publish` 一个 job。release 的 AAX 件只出未签名的 `aax-unsigned-*` artifact(保留 30 天),**不进 `publish`**(签名与上传由维护者手工做,见 `docs/release.md` §7)。**任一平台失败(含 AAX 构建 / 打包)= 整个 tag 无产物**(fail-hard,不用 `continue-on-error`;处理办法见 `docs/release.md` §6.1)。
- `review-dispatch`:维护者评论 `/review` 显式触发(fork PR 唯一 AI 审查通道)。它**没有**迁到中央(中央 workflow 只接 `pull_request`,不接 `issue_comment`;且本仓的这条通道会签出 fork PR 代码并在 action 之后核对提交与符号链接),继续自带一份 prompt 与 `claude_args`;改 `claude-review.yml` 的 `model` / `focus` / `extra_prompt` 时,以及升级中央版本而中央 `claude_args` 的工具边界(如 deny 列表)有变化时,都要手动同步它。
- 成本纪律:runner 就低不就高(V-4 确认前一律 `ubuntu-latest`)、按量计费 bot 克制使用。**例外(待用户拍板)**:`build-and-validate-macos` 必须跑 GitHub 托管 macOS runner,且当前继承整个 `ci` 工作流的触发面、全开;AAX 目标让 macOS job 的编译与打包时间有所增加;若要收敛,给 job 加 label/事件闸门是最小改动。

## 5. 协议变更规范

`BRIDGE_CONTRACT.md` 是唯一协议真源。协议改动分级:

| 级别 | 定义 | 流程 |
|---|---|---|
| patch | 纯文档澄清,wire 零变化 | Bridge 仓单仓 PR 即可 |
| minor | 只增可选字段 / 新增消息类型(旧客户端忽略即可正常工作) | Bridge 仓 PR 合并 → 主仓开跟进 issue,可异步落地 |
| major | 改字段名/类型/字节布局/删消息/改必填语义 | 禁止直接做:必须先 RFC PR → 主仓同步实现新旧双读 → 两侧都上线后才移除旧路径;兼容窗口 ≥ 1 个插件 minor 版本 |

任何协议改动必须:① 写兼容性说明(旧客户端遇到新插件、新客户端遇到旧插件各自的行为);② 在本仓 CHANGELOG 的「契约变更」小节记录;③ 在 PR 描述里 @ 主仓维护者同步。

机器强制两道,分级对齐、覆盖面不同:`contract-guard`(带 `paths:` 过滤,只在触碰七个契约相关文件时才触发,因此**不能**配成
required check,否则不碰契约的 PR 会一直 pending)要求 PR body 含 `contract-impact: none|minor|major`;`branch-gate`(dev 的
required check,无 paths 过滤)的 Frozen-contract change guard 守同一组七个文件、分两档,并读 body 的最严 `contract-impact` 值:
**strict**(`src/WebSocketProtocol.{h,cpp}`、`src/BridgeApi.h`、`src/PcmFrame.h`)碰到即要求同一 PR 新增 `docs/contract-changes/<YYYYMMDD>-<slug>.md`
(模板 `docs/contract-changes/TEMPLATE.md`,兼容性说明①落在这里),自申报 `none` 不免检;**loose**(`BRIDGE_CONTRACT.md`、
`src/VstBridgeServer.{h,cpp}`)申报 `none`(纯文档澄清 / 登记快照 / 不动 wire 的重构)只登记不拦,minor / major 或未申报同样要求变更说明。

## 6. 环境与依赖

- Windows:JUCE(版本见 `.juce-version`)、CMake ≥3.22、MSVC 2022(静态 CRT `/MT`)、WebView2 SDK(NuGet,版本常量单一真源)+ WebView2 Evergreen Runtime、pluginval(版本见 `.pluginval-version`)、ixwebsocket(vcpkg `x64-windows-static`,**manifest 模式**:仓库根 `vcpkg.json` 以 `builtin-baseline` 40 位 commit + `overrides` 钉死 12.0.1,configure 期自动安装,不手工 `vcpkg install`)。
- macOS(Apple Silicon):JUCE 同一真源、CMake ≥3.22 + **Ninja**、Xcode command line tools(clang,`-Wall -Wextra -Wpedantic`)、pluginval 同一真源 + **`auval`**(AU 唯一验收工具,以输出里的 `AU VALIDATION SUCCEEDED` 判定,退出码不可靠)、ixwebsocket 走 CMake `FetchContent`(`IXWEBSOCKET_TAG` 钉 40 位 commit,与 Windows 侧 vcpkg 同版本;CI 预取源码进 `actions/cache` 后经 `FETCHCONTENT_SOURCE_DIR_IXWEBSOCKET` 喂给 configure)。产物为 **VST3 + AU + AAX**、**arm64-only**(v1 不出 universal / x86_64),VST3 / AU 不签名不公证,AAX 由维护者本机签名但不公证;CI runner = `macos-15`。构建细节见 `docs/build-macos.md`。
- 本地 gates(`scripts/gates.ps1`)目前仍是纯 Windows 实现(vswhere / VS 生成器 / nuget / `pluginval.exe`),mac 侧本地验收按 `docs/build-macos.md` 手工执行。
- AAX SDK 随 JUCE 自带(`juce_audio_plugin_client/AAX/SDK`),不需要另外下载。PACE wraptool / iLok 只在维护者本机使用;Avid 的评估工具(DigiShell / AAX Validator)与测试计划不入库、不分发、CI 不下载。
- 构建流水线不需要任何 secret(06 §3.1);review bot 用 secret(`CLAUDE_CODE_OAUTH_TOKEN` / `OPENCODE_GO_API_KEY_FOR_REVIEW` / `CLAUDE_API_KEY_FOR_PR_REVIEW`)。`OPENCODE_GO_API_KEY_FOR_REVIEW` 是**仓库级** secret(不是 org secret):2026-10-18 起**原先走 DeepSeek 直连的两个 bot**(`deepseek-review` / `pr-agent`)改经 OpenCode Go 网关(`https://opencode.ai/zen/go`),key 由 OpenCode 控制台签发,旧的 `DEEPSEEK_KEY` 停用。`claude-review` 仍用 `CLAUDE_CODE_OAUTH_TOKEN`(订阅 OAuth,非按量 key),不经网关。`pr-agent-claude` 用 **org 级** secret `CLAUDE_API_KEY_FOR_PR_REVIEW`(Claude API 按量 key),直连 `api.anthropic.com`,不经网关。四个 bot 的 secret 都由调用方 workflow 显式传给 `Synchain-oss/ci-workflows`(见各文件 `secrets:` 段)。

## 7. 跨仓库协议规范

`BRIDGE_CONTRACT.md` 是桥 #1(编辑器内 JS↔C++)+ 桥 #2(WebSocket)的唯一真源;默认端口 **9420** 在本仓断言三处一致(`src/BridgeApi.h` 的 `DefaultPort`、`web/bridge.js`、`web-preview/mock-server.mjs`,由本地 gate 检查);**另一端位于 Synchain 网页应用(闭源仓库),跨仓一致性由 `BRIDGE_CONTRACT.md` §四的文字约定保证**。

> ⚠️ 内容安全:本公开仓的 CLAUDE.md 不得写闭源主仓的文件路径或函数名。

## 8. 实时线程规则

`processBlock` / 音频回调内 —— 禁止:任何堆分配/释放(new/delete/malloc/free、std::vector 扩容、juce::String 构造、std::function 装非平凡可调用体、任何容器 insert/resize)、任何锁(std::mutex、juce::CriticalSection、SpinLock 的阻塞路径)、文件/网络/控制台 I-O、日志输出、抛出或捕获异常、调用 MessageManager / 触发 UI 更新 / beginChangeGesture 系列、任何可能阻塞的等待。

processBlock 内 —— 允许:预分配缓冲区上的定长运算、juce::ScopedNoDenormals、无锁 SPSC 环形缓冲读写(acquire/release 语义)、std::atomic 的 load/store/CAS(必须 is_always_lock_free)。

Bridge 特有:PCM 发送由后台发送线程经 SPSC ring 转投(移出音频线程,实时安全);慢/停滞客户端背压时丢最新帧(计入 `droppedPacketCount`),绝不阻塞音频回调。WebSocket 心跳由服务端独立线程每 ~5s 发 `ping`、超 ~12s 无 `pong` 则 `close(4408)`,不在音频线程做网络 I/O。

## 9. 分发链路

- 抽取为公开仓库后 **GitHub Releases 才是真正公开可下载的渠道**(private 仓的 Release 附件匿名下载走不通)。
- 版本号真源 = 顶层 `CMakeLists.txt` 的 `project(... VERSION)`;仓内 5 处镜像(web-preview 三个文件、`BRIDGE_CONTRACT.md` §三)用 `node scripts/bump-version.mjs X.Y.Z` 一次改齐,由 `scripts/check-version-mirrors.mjs` 守(`compliance` 与本地 gate 3e);网页侧(闭源仓库)存在一份下游版本镜像,发版后必须同步。Release 正文模板 = `docs/release-notes-template.md`。
- tag 格式 `vX.Y.Z`(去掉 `vst-` 前缀);首个公开 tag = `v1.4.0`(U6,历史事实——实际打 tag 以 CMake 当前 VERSION 为准,gate 强制相等)。**正式 tag 只打在 `prod` 上**:`feature/*` → `dev`(PR)→ `prod`(PR,只收 `dev`)→ 在 `prod` 的合并提交上打 tag(`docs/release.md` §5),`release.yml` 的 `gate` 强制检查 tag 的提交在 `prod` 历史里(是否为合并提交仍需人工确认)。`*-test` 结尾的冒烟 tag 跳过严格版本相等与 `prod` 检查、产物恒为 draft,可以打在任何分支上,改过发版链路后先用它端到端实跑(`docs/release.md` §5.1)。
- Release 资产两个平台各一个,均附同名 `.sha256`:`SynchainBridge-VST3-v<版本>-win64.zip`(VST3)与 `SynchainBridge-VST3-AU-v<版本>-macos-arm64.zip`(VST3 + AU,arm64-only,不签名不公证)。另有两个 AAX 资产 `SynchainBridge-AAX-v<版本>-win64.zip` 与 `SynchainBridge-AAX-v<版本>-macos-arm64.zip`,由维护者签名后**手工上传**到 draft Release(Windows x64 自 v1.6.0 起发布,macOS arm64 自 v1.6.2 起发布;macOS 件每次都要在借用的 Mac 上插 iLok 签名)。打包与签名的唯一真源 = `scripts/package.ps1` / `scripts/package-macos.sh` / `scripts/package-aax.ps1` / `scripts/package-aax-macos.sh` / `scripts/sign-aax.ps1` / `scripts/sign-aax-macos.sh`,绝不在 workflow 里内联打包命令。
- R2 固定 key 覆盖上传是否保留由 08 文档决策;本仓不默认启用。

## 10. 标签

词表的唯一真源是 [.github/labels.json](./.github/labels.json),各标签的判据见[组织标签标准](https://github.com/synchain-oss/ci-workflows/blob/main/labels/README.md)。不要在 GitHub 上临时新建词表外的标签。

- agent 开 issue:恰好一个 `type/` 加一个 `prio/`,不打 `status/needs-triage`(它只用于还没分拣的外来 issue)。
- 评审里留到以后做的意见,开 issue 时另加 `source/review`。
- PR 同样恰好一个 `type/` 加一个 `prio/`,有关联 issue 时沿用它的。
- 只跟 AAX 有关的(含签名)加 `format/aax`。
- `flag/frozen-contract` 只表示触及冻结契约(§5),不代表已批准,批准后也不摘;等维护者批准期间另加 `status/needs-decision`,批准后摘掉后者。`branch-gate` 不读标签,只认变更说明文档。
- `docs/contract-changes/` 里的旧文档仍写 `status/frozen-contract`,那是改名前的历史记录,不改。
