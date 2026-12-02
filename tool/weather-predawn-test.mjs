// tool/weather-predawn-test.mjs —— 清晨预设回归测试
// 目的：防止以后改天气权重 / 雾参数时，把 predawn 的 450~3800 / 0.95 / 124 118 114 悄悄改掉。
// 运行：node tool/weather-predawn-test.mjs
import assert from "node:assert/strict";
import { decideWeather, TIME_TABLE } from "./lib/weather.mjs";

// 1) 权重必须仍然是 1，predawn 只能手动选，不参与自动抽签
const total = TIME_TABLE.reduce((sum, item) => sum + item.p, 0);
assert.equal(total, 1.0, `时段权重合计应为 1，实际 ${total}`);
assert.equal(TIME_TABLE.find((x) => x.id === "predawn")?.p, 0, "predawn 不应参与自动抽签");

// 2) 清晨 + 晴天：对齐七图最终城市视觉
const wx = decideWeather({ weather: "clear", time: "predawn", rng: () => 0.5 });
assert.equal(wx.time, "predawn");
assert.equal(wx.weather, "clear");
assert.equal(wx.fog, "124 118 114");
assert.equal(wx.fogStart, 450);
assert.equal(wx.fogEnd, 3800);
assert.equal(wx.fogDensity, 0.95);
assert.equal(wx.night, false);
assert.equal(wx.sun, false);

// 3) 自动抽签不能抽到 predawn（p=0 的条目不应被 pick 命中）
for (let i = 0; i < 100; i++) {
  const auto = decideWeather({ weather: "auto", time: "auto", rng: () => (i + 0.5) / 100 });
  assert.notEqual(auto.time, "predawn", "自动时段不应抽到 predawn");
}

console.log("PASS weather-predawn-test：predawn 450/3800/0.95/124 118 114，自动抽签不含 predawn");
