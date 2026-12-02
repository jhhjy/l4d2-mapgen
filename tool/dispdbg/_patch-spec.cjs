const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
const before = t;

// A. 引入规格表
t = t.replace(
  'import { decideWeather, nightLights } from "./lib/weather.mjs";',
  'import { decideWeather, nightLights } from "./lib/weather.mjs";\nimport { ZONES, SPEC, zoneSpec } from "./lib/level-spec.mjs";'
);

// B. 区段宽度从规格表来
t = t.replace(
  "    // 按 SDK 源图实测尺度收窄：官图街道约 13~26m、巷子 4~8m、广场 30~60m\n    const zoneWidth = { street: 24, alley: 8, plaza: 45, finale: 60 };",
  "    const zoneWidth = Object.fromEntries(Object.entries(ZONES).map(([k, v]) => [k, v.width]));"
);

// C. 路面宽度
t = t.replace('u((routeZones[i] === "alley") ? 6 : 9)', "u(zoneSpec(routeZones[i]).road)");

// D. 掩体宽度/高度/间距
t = t.replace(
  'const zw = ({ street: 24, alley: 8, plaza: 45, finale: 60 })[routeZones[i]] || 24;',
  "const zw = zoneSpec(routeZones[i]).width;"
);
t = t.replace("const w2 = 160 + Math.round(rng() * 3) * 64, h2 = 72;", "const w2 = SPEC.corridor.coverW + Math.round(rng() * 3) * 64, h2 = SPEC.corridor.coverH;");
t = t.replace("const k = Math.max(1, Math.round(len / 1100));", "const k = Math.max(1, Math.round(len / SPEC.corridor.coverStep));");

// E. 安全屋层高/门宽
t = t.replace("const half = 200, th = 16, hgt = 240, doorW = 130;", "const half = 200, th = SPEC.wallThickness, hgt = SPEC.safeRoom.h, doorW = SPEC.doorWidth;");

// F. 建筑：底层层高/门洞
t = t.replace("const gh = Math.min(u(4.2), totalH * 0.45);", "const gh = Math.min(SPEC.interiorCeiling, totalH * 0.45);");
t = t.replace("const doorW = Math.max(48, u(1.6));", "const doorW = SPEC.doorWidth;");
t = t.replace("const doorH = Math.min(gh - 8, u(2.4));", "const doorH = Math.min(gh - 8, SPEC.doorHeight);");
t = t.replace("const wt = 16, doorGap = 96, inset = 28;", "const wt = SPEC.wallThickness, doorGap = SPEC.doorGap, inset = 28;");

const changed = t !== before;
fs.writeFileSync(p, t);
console.log("changed:", changed);
console.log("remaining u(4.2):", (t.match(/u\(4\.2\)/g) || []).length,
  "| 96 固定:", (t.match(/doorGap = 96/g) || []).length,
  "| zoneSpec:", (t.match(/zoneSpec\(/g) || []).length);
