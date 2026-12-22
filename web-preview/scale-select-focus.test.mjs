// Copyright (c) 2026 Synchain
//
// SPDX-License-Identifier: GPL-3.0-or-later

// 「界面缩放」下拉收起时的键盘焦点样式(node:test,零依赖)。
// 基础规则写了 outline: none,所以必须另有一条 :focus-visible 描边,且不能放进
// @supports (appearance: base-select),否则走原生弹窗的旧引擎仍看不到焦点。
// 这里只做源码文本断言,实际观感要在浏览器或插件窗口里看。
//
// 运行:node --test web-preview/scale-select-focus.test.mjs(仓库根)

import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const css = readFileSync(
  new URL("../web/styles.css", import.meta.url),
  "utf8",
).replace(/\/\*[\s\S]*?\*\//g, "");

test("收起态缩放下拉有 :focus-visible 描边,且在 @supports 之外", () => {
  // 先去掉 @supports 整块(其中只有一层嵌套规则),这样规则即使没缩进地挪进去也会失败。
  const topLevel = css.replace(
    /@supports\b[^{]*\{(?:[^{}]|\{[^{}]*\})*\}/g,
    "",
  );
  const rule = topLevel.match(
    /^#vst-root \[data-scale\]:focus-visible\s*\{([^}]*)\}/m,
  );
  assert.ok(rule, "styles.css 顶层缺少 #vst-root [data-scale]:focus-visible");
  assert.match(
    rule[1],
    /outline:\s*[1-9][\d.]*px\s+solid\s/,
    "焦点规则应给出非零宽度的实线 outline",
  );
});
