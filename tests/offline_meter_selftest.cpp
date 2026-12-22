// Copyright (c) 2026 Synchain
//
// SPDX-License-Identifier: GPL-3.0-or-later

// src/OfflineMeterGate.h 的自测:电平只在「刚进入 AAX 离线」的那一块清一次,结束后恢复,再次进入再清一次;
// 非 AAX 恒为 Live。同时钉住清零依赖的 AudioMeter 行为:resetHold() 之后旧峰值不会带进恢复后的读数。
// 只依赖标准库(AudioMeter 也是),不链接 JUCE;处理器侧的接线由 scripts/processor-wiring.test.mjs 断言。

#include "AudioMeter.h"
#include "OfflineMeterGate.h"
#include <cstdio>

namespace
{
int gChecks = 0;
int gFailures = 0;

void check(bool ok, const char* what, int line)
{
    ++gChecks;
    if (!ok)
    {
        ++gFailures;
        std::printf("FAIL  line %d: %s\n", line, what);
    }
}
} // namespace

#define CHECK(cond) check((cond), #cond, __LINE__)

int main()
{
    using synchain::BlockMode;

    // ---- AAX:实时 → 离线 → 实时 → 离线 ----------------------------------------
    {
        synchain::OfflineMeterGate gate;
        CHECK(gate.next(true, false) == BlockMode::Live);
        CHECK(gate.next(true, true) == BlockMode::EnterOffline);
        CHECK(gate.next(true, true) == BlockMode::Offline);
        CHECK(gate.next(true, true) == BlockMode::Offline);
        CHECK(gate.next(true, false) == BlockMode::Live);
        CHECK(gate.next(true, false) == BlockMode::Live);
        CHECK(gate.next(true, true) == BlockMode::EnterOffline);
        CHECK(gate.next(true, true) == BlockMode::Offline);
    }

    // ---- 实例第一块就在离线里:也要清一次 ----------------------------------------
    {
        synchain::OfflineMeterGate gate;
        CHECK(gate.next(true, true) == BlockMode::EnterOffline);
    }

    // ---- VST3 / AU:non-realtime 不影响计量与推流 ----------------------------------
    {
        synchain::OfflineMeterGate gate;
        CHECK(gate.next(false, false) == BlockMode::Live);
        CHECK(gate.next(false, true) == BlockMode::Live);
        CHECK(gate.next(false, true) == BlockMode::Live);
    }

    // ---- 静音底值与峰值保持复位 ----------------------------------------------------
    {
        const synchain::MeterLevels silence{};
        CHECK(silence.left == -60.0f && silence.right == -60.0f && silence.peak == -60.0f);

        const float loud[] = {1.0f, 1.0f};
        const float quiet[] = {0.1f, 0.1f}; // -20 dBFS
        synchain::AudioMeter meter;
        meter.process(loud, 1);
        meter.process(quiet, 1);
        CHECK(meter.getLevels().peak > -0.1f); // 不复位时旧峰值仍在保持
        meter.resetHold();
        meter.process(quiet, 1);
        CHECK(meter.getLevels().peak < -19.9f);
    }

    std::printf("offline_meter_selftest: %d checks, %d failures\n", gChecks, gFailures);
    return gFailures == 0 ? 0 : 1;
}
