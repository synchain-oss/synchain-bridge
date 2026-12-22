// Copyright (c) 2026 Synchain
//
// SPDX-License-Identifier: GPL-3.0-or-later

#pragma once

// 声道布局的接受规则(SynchainBridgeAudioProcessor::isBusesLayoutSupported 的唯一判定处)。
// 只依赖标准库,由 tests/bus_layout_selftest.cpp 钉死;处理器侧只负责把 juce::AudioChannelSet 映射成
// StemLayout,接线由 scripts/processor-wiring.test.mjs 守。

namespace synchain::buslayout
{

// Other = 除 mono / stereo 之外的一切:环绕声、未启用的总线,以及**声道数为 2 但不是 stereo** 的布局。
// 映射必须比具体布局,不能只看声道数。
enum class StemLayout
{
    Mono,
    Stereo,
    Other
};

constexpr bool isSupported(bool isAax, StemLayout in, StemLayout out) noexcept
{
    // VST3 / AU:保持 JUCE 默认(恒 true),与 1.5.x 逐字等价 —— 已存工程的声道协商结果不变。
    if (!isAax)
        return true;

    // AAX:只登记 mono→mono('jcbb')、stereo→stereo('jccc') 两个 stem 组合。JUCE 按这里的结果生成
    // PlugIn ID,ID 会写进 Pro Tools 会话,**发版后只许加不许删**。mono→stereo 不给:processBlock 不写
    // buffer,多出的输出声道无定义。
    return in == out && in != StemLayout::Other;
}

} // namespace synchain::buslayout
