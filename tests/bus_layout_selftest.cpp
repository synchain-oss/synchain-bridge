// Copyright (c) 2026 Synchain
//
// SPDX-License-Identifier: GPL-3.0-or-later

// src/BusLayoutPolicy.h 的自测:3x3 种输入 / 输出组合逐格写死期望值,不从实现反推。
// AAX 的两个 true 对应 PlugIn ID 'jcbb' / 'jccc',已随版本发布并写进 Pro Tools 会话:这两行只许新增同类,
// 不许改成 false。只 include 那一个头 + 标准库,不链接 JUCE。
// 「处理器真的调用它、映射没有退化成按声道数判断」由 scripts/processor-wiring.test.mjs 断言。

#include "BusLayoutPolicy.h"
#include <cstdio>

int main()
{
    using synchain::buslayout::isSupported;
    using synchain::buslayout::StemLayout;

    struct Case
    {
        StemLayout in;
        StemLayout out;
        bool aax;
        const char* name;
    };
    constexpr Case cases[] = {
        {StemLayout::Mono, StemLayout::Mono, true, "mono -> mono (jcbb)"},
        {StemLayout::Stereo, StemLayout::Stereo, true, "stereo -> stereo (jccc)"},
        {StemLayout::Mono, StemLayout::Stereo, false, "mono -> stereo"},
        {StemLayout::Stereo, StemLayout::Mono, false, "stereo -> mono"},
        {StemLayout::Other, StemLayout::Other, false, "surround -> surround"},
        {StemLayout::Other, StemLayout::Mono, false, "other/disabled -> mono"},
        {StemLayout::Other, StemLayout::Stereo, false, "other/disabled -> stereo"},
        {StemLayout::Mono, StemLayout::Other, false, "mono -> other/disabled"},
        {StemLayout::Stereo, StemLayout::Other, false, "stereo -> other/disabled"},
    };

    int checks = 0;
    int failures = 0;
    for (const auto& c : cases)
    {
        ++checks;
        if (isSupported(true, c.in, c.out) != c.aax)
        {
            ++failures;
            std::printf("FAIL  AAX %s: expected %s\n", c.name, c.aax ? "accepted" : "rejected");
        }
        ++checks;
        if (!isSupported(false, c.in, c.out))
        {
            ++failures;
            std::printf("FAIL  VST3/AU %s: expected accepted\n", c.name);
        }
    }

    std::printf("bus_layout_selftest: %d checks, %d failures\n", checks, failures);
    return failures == 0 ? 0 : 1;
}
