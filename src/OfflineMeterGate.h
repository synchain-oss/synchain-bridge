// Copyright (c) 2026 Synchain
//
// SPDX-License-Identifier: GPL-3.0-or-later

#pragma once

// AAX 离线渲染(offline bounce / Track Commit / Freeze)期间 processBlock 该做什么。
// 离线期间不计量、不推流;但刚进入的那一块要把电平清成静音底值一次,否则插件界面与网页端的电平表会停在
// 进入离线前的最后一帧(#59)。只依赖标准库,由 tests/offline_meter_selftest.cpp 钉死。

namespace synchain
{

enum class BlockMode
{
    Live, // 照常计量、推流
    EnterOffline, // 刚进入离线:清一次电平,然后直通返回
    Offline // 离线中:直通返回
};

// 状态只由音频线程读写(processBlock 由宿主串行调用),故非原子;不分配、不加锁(CLAUDE.md §8)。
class OfflineMeterGate
{
public:
    // 只对 AAX 生效:VST3 / AU 的离线导出照常计量推流(行为与 1.5.x 一致)。
    BlockMode next(bool isAax, bool isNonRealtime) noexcept
    {
        const bool wasOffline = mOffline;
        mOffline = isAax && isNonRealtime;
        if (!mOffline)
            return BlockMode::Live;
        return wasOffline ? BlockMode::Offline : BlockMode::EnterOffline;
    }

private:
    bool mOffline = false;
};

} // namespace synchain
