const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
if (t.includes("未装进游戏")) { console.log("already"); process.exit(0); }

const anchor = "  // —— 统一发射树木：此时建筑与安全屋都已就位，压到它们身上的一律不生成 ——";
const lines = [
  "  // —— 自定义材质自检：coord2map/* 与 web/* 必须真的装进游戏，否则 Hammer 里是红黑格 ——",
  "  {",
  "    const used = new Set();",
  "    for (const s of doc.solids) {",
  "      for (const m of s.matchAll(/\"material\"\\s+\"([^\"]+)\"/g)) used.add(m[1]);",
  "    }",
  "    const custom = [...used].filter((m) => /^(coord2map|web)\\//i.test(m));",
  "    const missing = custom.filter((m) => !existsSync(join(gameDir, \"materials\", m + \".vmt\")));",
  "    stats.customMaterials = custom.length;",
  "    stats.missingMaterials = missing.length;",
  "    if (missing.length) {",
  "      log(`⚠ 有 ${missing.length} 个自定义材质没装进游戏（Hammer 里会显示红黑格）：${missing.join(\", \")}`);",
  "      log(\"   → 点 GUI 的「装材质到游戏」，或把 tool/generated/materials/ 下的目录复制到 left4dead2/materials/\");",
  "    }",
  "  }",
  "",
];
t = t.replace(anchor, lines.join("\n") + anchor);
fs.writeFileSync(p, t);
console.log("material self-check added");
