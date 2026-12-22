// Copyright (c) 2026 Synchain
//
// SPDX-License-Identifier: GPL-3.0-or-later

// =============================================================================
// processor-wiring.test.mjs —— src/PluginProcessor.cpp 的接线断言(node:test + node:assert,零依赖)
//
//   node --test scripts/processor-wiring.test.mjs
//
// tests/*_selftest.cpp 只能钉纯逻辑头文件自身,钉不住「处理器真的调用它」(那要链 JUCE)。这里对源码做文本
// 断言补上。compliance workflow 与 scripts/gates.ps1 的 gate 3i 跑的是同一个文件。
// =============================================================================

import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

// 去掉注释再压平空白:注释里提到的函数名不算数,clang-format 折行也不影响匹配。
const code = readFileSync(
  new URL("../src/PluginProcessor.cpp", import.meta.url),
  "utf8",
)
  .replace(/\/\*[\s\S]*?\*\//g, "")
  .replace(/\/\/[^\n]*/g, "")
  .replace(/\s+/g, " ");

// 取函数体:从签名后的第一个 { 起按括号配对。
function body(signature) {
  const at = code.indexOf(signature);
  assert.notEqual(at, -1, `PluginProcessor.cpp 里找不到 ${signature}`);
  const open = code.indexOf("{", at);
  let depth = 0;
  for (let i = open; i < code.length; i++) {
    if (code[i] === "{") depth++;
    else if (code[i] === "}" && --depth === 0) return code.slice(open + 1, i);
  }
  assert.fail(`${signature} 的花括号不配对`);
}

test("isBusesLayoutSupported 只做映射,判定全部交给 buslayout::isSupported", () => {
  assert.equal(
    body("SynchainBridgeAudioProcessor::isBusesLayoutSupported(").trim(),
    "return buslayout::isSupported(wrapperType == wrapperType_AAX, " +
      "toStemLayout(layouts.getMainInputChannelSet()), " +
      "toStemLayout(layouts.getMainOutputChannelSet()));",
  );
});

test("toStemLayout 比具体布局,不按声道数判断", () => {
  assert.equal(
    body("buslayout::StemLayout toStemLayout(").trim(),
    "if (set == juce::AudioChannelSet::mono()) return buslayout::StemLayout::Mono; " +
      "if (set == juce::AudioChannelSet::stereo()) return buslayout::StemLayout::Stereo; " +
      "return buslayout::StemLayout::Other;",
  );
});
