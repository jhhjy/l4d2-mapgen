const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");

// 1) 删掉之前插错位置的自检块
const startMark = "  // —— 自定义材质自检：coord2map/* 与 web/* 必须真的装进游戏，否则 Hammer 里是红黑格 ——";
const endMark = "  // —— 统一发射树木：此时建筑与安全屋都已就位，压到它们身上的一律不生成 ——";
const i1 = t.indexOf(startMark), i2 = t.indexOf(endMark);
if (i1 >= 0 && i2 > i1) { t = t.slice(0, i1) + t.slice(i2); console.log("removed old block"); }

// 2) 插到打包之前（那时 gameDir 已定义）
const anchor = "  // 14) 打包成 addon .vpk（地图 + 材质 一体，放进 addons 就能玩）";
if (!t.includes(anchor)) { console.log("anchor missing"); process.exit(1); }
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
console.log("material self-check moved");
