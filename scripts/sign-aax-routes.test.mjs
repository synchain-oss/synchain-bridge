// Copyright (c) 2026 Synchain
//
// SPDX-License-Identifier: GPL-3.0-or-later

// =============================================================================
// sign-aax-routes.test.mjs —— AAX 签名脚本只留一种签名身份、一种发布者(node:test + node:assert,零依赖)
//
//   node --test scripts/sign-aax-routes.test.mjs      (需要 pwsh 7.3+ 与 bash)
//
// -KeyFile 与 customer number 两条备选路径从没真签过,已移除(#69)。这里守两件事:参数不再存在;
// 对应的 wraptool 原生 flag 也不能经 -ExtraWraptoolArgs / --extra-arg 绕回来。
// 读参数表与源码,另用必定在参数阶段失败的参数启动两个签名脚本;不签名,任何平台都能跑。
// =============================================================================

import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const run = (cmd, args) =>
  spawnSync(cmd, args, { cwd: ROOT, encoding: "utf8" });

const REMOVED_WRAPTOOL_FLAGS = [
  "--keyfile",
  "--keypassword",
  "--customernumber",
  "--customername",
  "--productname",
];
// 短写法(如 -P = --keypassword):两个脚本都要拦的字母,照 wraptool 6.0.1 `help` 的别名表
const MANAGED_SHORT_FLAGS = [..."apPGWCNUIkio"];

test("sign-aax.ps1:只有 -CertThumbprint / -WcGuid,没有 pfx 与 customer number 参数", () => {
  const r = run("pwsh", [
    "-NoProfile",
    "-NonInteractive",
    "-Command",
    "(Get-Command ./scripts/sign-aax.ps1).Parameters.Keys -join ','",
  ]);
  assert.equal(r.status, 0, r.stderr);
  const params = r.stdout.trim().split(",");
  for (const p of ["CertThumbprint", "WcGuid", "LegacySha1Digest"])
    assert.ok(params.includes(p), `缺参数 -${p}`);
  for (const p of ["KeyFile", "CustomerNumber", "CustomerName", "ProductName"])
    assert.ok(!params.includes(p), `不应再有参数 -${p}`);
});

test("sign-aax.ps1:多出来的裸值报错,不按位置绑到 -Account 等参数上", () => {
  const r = run("pwsh", [
    ...["-NoProfile", "-NonInteractive", "-File", "scripts/sign-aax.ps1"],
    ...["-UnsignedZip", "none.zip", "-CertThumbprint", "0".repeat(40)],
    ...["-WcGuid", "00000000-0000-0000-0000-000000000000", "-DryRun"],
    ...["-ExtraWraptoolArgs", "--timestampretry", "120"],
  ]);
  assert.notEqual(r.status, 0);
  const out = r.stdout + r.stderr;
  assert.ok(out.includes("120") && !out.includes("[PASS]"), out);
});

test("sign-aax-macos.sh:customer number 参数按未知参数拒收", () => {
  for (const a of ["--customer-number", "--customer-name", "--product-name"]) {
    const r = run("bash", ["scripts/sign-aax-macos.sh", a, "x"]);
    assert.notEqual(r.status, 0);
    assert.ok(r.stderr.includes(`unknown argument: ${a}`), r.stderr);
  }
});

test("移除的 wraptool flag 仍在透传参数的拦截表里(长写法与短写法)", () => {
  for (const [file, longRe, shortRe] of [
    [
      "scripts/sign-aax.ps1",
      /^\$ManagedFlagRe\s*=\s*'(.+)'\r?$/m,
      /^\$ManagedShortFlagRe\s*=\s*'\^-\[(\w+)\]'\r?$/m,
    ],
    [
      "scripts/sign-aax-macos.sh",
      /^managed_re='(.+)'$/m,
      /^\s*-\[(\w+)\]\*\) p0_err=/m,
    ],
  ]) {
    const src = readFileSync(join(ROOT, file), "utf8");
    const long = src.match(longRe);
    const short = src.match(shortRe);
    assert.ok(long && short, `${file} 里找不到拦截表`);
    for (const f of REMOVED_WRAPTOOL_FLAGS)
      assert.match(f, new RegExp(long[1]), `${file} 没有拦 ${f}`);
    for (const c of MANAGED_SHORT_FLAGS)
      assert.ok(short[1].includes(c), `${file} 没有拦短写法 -${c}`);
  }
});
