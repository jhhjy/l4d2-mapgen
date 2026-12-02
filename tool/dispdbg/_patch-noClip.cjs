const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
let n = 0;
const rep = (a, b) => { if (t.includes(a)) { t = t.split(a).join(b); n++; } else console.log("miss:", a.slice(0, 50)); };

// 1) 增加"是否落在建筑占地内"的判定（obstacles 是所有建筑的 AABB）
rep(`  const occFree = (x, y, r) => {`,
`  // 建筑占地判定：树/灯/道具/物资/刷怪点都不许落在楼里（AABB 外扩 pad）
  const inBuilding = (x, y, pad = 0) =>
    obstacles.some(([x0, y0, x1, y1]) => x >= x0 - pad && x <= x1 + pad && y >= y0 - pad && y <= y1 + pad);

  const occFree = (x, y, r) => {`);

// 2) 树：不许落在建筑里
rep(`      if (!occFree(x, y, Math.max(20, u(1.4)))) { stats.treeOverlap = (stats.treeOverlap || 0) + 1; return; }`,
    `      if (!occFree(x, y, Math.max(20, u(1.4)))) { stats.treeOverlap = (stats.treeOverlap || 0) + 1; return; }
      if (inBuilding(x, y, 30)) { stats.treeInBuilding = (stats.treeInBuilding || 0) + 1; return; }`);

// 3) 路灯：不许插进楼里
rep(`      if (!occFree(x, y, Math.max(16, u(0.7)))) return;
      if (onRoad(x, y, 40)) { stats.lampOnRoad = (stats.lampOnRoad || 0) + 1; return; }`,
    `      if (!occFree(x, y, Math.max(16, u(0.7)))) return;
      if (inBuilding(x, y, 24)) return;
      if (onRoad(x, y, 40)) { stats.lampOnRoad = (stats.lampOnRoad || 0) + 1; return; }`);

// 4) 物资 / 刷怪点：不许在楼里
rep(`        if (!inRect([px, py]) || occAt(px, py, 30)) continue;`,
    `        if (!inRect([px, py]) || occAt(px, py, 30) || inBuilding(px, py, 40)) continue;`);
rep(`      if (!inRect([zx, zy])) continue;
      doc.entity("info_zombie_spawn"`,
    `      if (!inRect([zx, zy]) || inBuilding(zx, zy, 40)) continue;
      doc.entity("info_zombie_spawn"`);

// 5) 联网照片贴图默认关闭（未装进游戏会变成红黑格），水面换成确认存在的材质
rep('webTextures: !flag(args["no-web-textures"], false),', 'webTextures: flag(args["web-textures"], false),   // 默认关：联网照片贴图需先装进游戏，否则 Hammer 里是红黑格');
rep('"liquids/water_c2m1"', '"sewage/urban_sewagewater01"');

fs.writeFileSync(p, t);
console.log("patched:", n);
