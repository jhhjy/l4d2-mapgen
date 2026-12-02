import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");

// 功能分区函数
if (!s.includes("function zoneFor")) {
  const anchor = "function roomThemeFor(tags, levels) {";
  const helper = `// 城市规划功能分区：按 OSM 标签归类
function zoneFor(tags) {
  const t = tags || {};
  const s = Object.entries(t).map(([k, v]) => k + "=" + v).join(" ").toLowerCase();
  if (/shop|retail|commercial|mall|market|restaurant|cafe|bank/.test(s)) return "commercial";
  if (/office|business|company|government|administration/.test(s)) return "office";
  if (/industrial|warehouse|factory|works|depot|logistics/.test(s)) return "industrial";
  if (/school|university|hospital|clinic|museum|library|civic|public/.test(s)) return "public";
  if (/apartment|residential|house|dwelling|hotel|hostel|bed/.test(s)) return "residential";
  return "residential";
}
${anchor}`;
  s = s.replace(anchor, helper);
}

// z1 改为 let，并加高度控制
s = s.replace("    const z1 = isStation", "    let z1 = isStation");
const anchor2 = "    const totalH = z1 - bBase;";
const insert = `    // 规划高度控制：商业中心高、居住中、工业低、公共中
    const zone = zoneFor(b.tags);
    stats.zones = stats.zones || {};
    stats.zones[zone] = (stats.zones[zone] || 0) + 1;
    const zoneCapM = zone === "commercial" ? 42 : zone === "office" ? 55 : zone === "industrial" ? 16 : zone === "public" ? 24 : 28;
    const zoneMinM = zone === "commercial" ? 8 : zone === "industrial" ? 4 : 6;
    if (!isStation && !isTower && !isTower) {
      const hM = (z1 - bBase) / u(1);
      const clamped = Math.max(zoneMinM, Math.min(zoneCapM, hM));
      z1 = bBase + u(clamped);
    }
    const totalH = z1 - bBase;`;
if (!s.includes("规划高度控制")) {
  if (!s.includes(anchor2)) throw new Error("totalH marker missing");
  s = s.replace(anchor2, insert);
}
writeFileSync(p, s, "utf8");
console.log("patched zoning height control");
