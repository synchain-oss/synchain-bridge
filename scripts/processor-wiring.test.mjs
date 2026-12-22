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

test("processBlock 刚进入 AAX 离线时清一次电平再返回,之后才是计量与推流", () => {
  const block = body("SynchainBridgeAudioProcessor::processBlock(");
  const gate =
    "const auto mode = mOfflineMeterGate.next(wrapperType == wrapperType_AAX, isNonRealtime()); " +
    "if (mode == BlockMode::EnterOffline) " +
    "{ mMeter.resetHold(); mMeterFrameCounter = 0; publishMeter(MeterLevels{}); } " +
    "if (mode != BlockMode::Live) return;";
  const at = block.indexOf(gate);
  assert.notEqual(at, -1, "processBlock 的离线分支与约定不符");
  assert.ok(at < block.indexOf("mMeter.process("), "离线分支必须在计量之前");
  assert.ok(at < block.indexOf("pushPcm("), "离线分支必须在推流之前");
});

test("publishMeter 同时更新界面读的原子量与网页端的 pushMeter", () => {
  const publish = body("SynchainBridgeAudioProcessor::publishMeter(");
  for (const needle of [
    "mMeterLdb.store(levels.left,",
    "mMeterRdb.store(levels.right,",
    "mMeterPeak.store(levels.peak,",
    "mBridgeServer.pushMeter(levels.left, levels.right, levels.peak);",
  ])
    assert.ok(publish.includes(needle), `publishMeter 缺少 ${needle}`);
});
