import { readFileSync, readdirSync, writeFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";

const dir = "reports/decompiled";
const files = readdirSync(dir).filter((f) => f.endsWith(".vmf"));
const stepStats = [];
const elevatorStats = [];
const ladderStats = [];
const roomLights = [];

function blocks(text) {
  const out = [];
  let d = 0, s = -1;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (ch === "{") { if (d === 0) s = i; d++; }
    else if (ch === "}") { d--; if (d === 0 && s >= 0) { out.push(text.slice(s + 1, i)); s = -1; } }
  }
  return out;
}

for (const f of files) {
  const text = readFileSync(join(dir, f), "utf8");
  // entity blocks for elevator/ladder
  for (const b of blocks(text)) {
    const cls = (b.match(/"classname"\s+"([^"]+)"/) || [])[1];
    if (!cls) continue;
    const pts = [...b.matchAll(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g)].map((m) => [+m[1], +m[2], +m[3]]);
    if (!pts.length) continue;
    const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
    const bb = [Math.min(...xs), Math.min(...ys), Math.min(...zs), Math.max(...xs), Math.max(...ys), Math.max(...zs)];
    if (cls === "func_elevator") elevatorStats.push({ map: f, size: [bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]], z0: bb[2], z1: bb[5] });
    if (cls === "func_simpleladder") ladderStats.push({ map: f, size: [bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]] });
  }
  // world stair-step candidate solids: parse "solid" blocks
  let idx = 0;
  while ((idx = text.indexOf("solid", idx)) >= 0) {
    const brace = text.indexOf("{", idx);
    if (brace < 0) break;
    let d = 0, e = brace;
    for (; e < text.length; e++) { if (text[e] === "{") d++; else if (text[e] === "}") { d--; if (d === 0) break; } }
    const body = text.slice(brace + 1, e);
    idx = e + 1;
    const pts = [...body.matchAll(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g)].map((m) => [+m[1], +m[2], +m[3]]);
    if (pts.length < 4) continue;
    const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), z0 = Math.min(...zs), z1 = Math.max(...zs);
    const w = x1 - x0, dep = y1 - y0, h = z1 - z0;
    const mat = (body.match(/"material"\s+"([^"]+)"/) || [])[1] || "";
    // 台阶候选：薄、矩形、长宽比例像踏板
    if (h >= 6 && h <= 20 && ((w >= 64 && w <= 320 && dep <= 64) || (dep >= 64 && dep <= 320 && w <= 64))) {
      stepStats.push({ map: f, w: Math.round(w), dep: Math.round(dep), h: Math.round(h), z: Math.round(z0), mat });
    }
  }
}
function dist(arr, key) {
  const v = arr.map((x) => x[key]).sort((a, b) => a - b);
  return { n: v.length, min: v[0] || 0, p50: v[Math.floor(v.length / 2)] || 0, p90: v[Math.floor(v.length * 0.9)] || 0, max: v[v.length - 1] || 0 };
}
const report = {
  maps: files.length,
  elevator: { n: elevatorStats.length, sizes: elevatorStats.map((e) => e.size.map((v) => Math.round(v))), floors: elevatorStats.map((e) => e) },
  ladder: { n: ladderStats.length, sizes: ladderStats.slice(0, 30).map((e) => e.size.map((v) => Math.round(v))) },
  stepCandidates: { n: stepStats.length, h: dist(stepStats, "h"), w: dist(stepStats, "w"), dep: dist(stepStats, "dep"), samples: stepStats.slice(0, 30) },
};
mkdirSync("reports", { recursive: true });
writeFileSync("reports/official-measurements.json", JSON.stringify(report, null, 2), "utf8");
const md = ["# 官方图结构测量", "", `- 地图：${files.length}`, "", "## 电梯", `- func_elevator：${elevatorStats.length} 个`, ...elevatorStats.slice(0, 10).map((e) => `  - ${e.map}: 尺寸 ${e.size.map((v) => Math.round(v)).join(" x ")}`), "", "## 爬梯", `- func_simpleladder：${ladderStats.length} 个`, "", "## 台阶候选（brush bbox）", `- 候选数：${stepStats.length}`, `- 级高 h：min ${report.stepCandidates.h.min} / p50 ${report.stepCandidates.h.p50} / p90 ${report.stepCandidates.h.p90} / max ${report.stepCandidates.h.max}`, `- 踏板宽 w：p50 ${report.stepCandidates.w.p50}`, `- 踏板深 dep：p50 ${report.stepCandidates.dep.p50}`];
writeFileSync("reports/official-measurements.md", md.join("\n"), "utf8");
console.log(md.join("\n"));
