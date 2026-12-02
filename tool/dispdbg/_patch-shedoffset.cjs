const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
let n = 0;
const rep = (a, b) => { if (t.includes(a)) { t = t.split(a).join(b); n++; } else console.log("miss:", a.slice(0, 40)); };

// 1) 声明房间中心（路侧安全屋）
rep("  let routeZones = [];", "  let routeZones = [];\n  let startRoomCenter = null;\n  let endRoomCenter = null;");

// 2) 出生点：把安全屋挪到路侧（后撤一个房间），出生点随之进屋
rep(`  if (!start) start = findFreeSpot(cx, cy, obstacles) || [cx, cy];
  const startZ = H(start[0], start[1]) + 32;
  doc.entity("info_player_start", { origin: \`\${r2(start[0])} \${r2(start[1])} \${r2(startZ)}\`, angles: "0 0 0" });`,
`  if (!start) start = findFreeSpot(cx, cy, obstacles) || [cx, cy];
  // 安全屋不必在路中心：沿"背离路线"方向后撤一个房间，让出主通道，门朝路开
  {
    const nxt = routePts && routePts.length > 1 ? routePts[1] : [cx, cy];
    const dx = nxt[0] - start[0], dy = nxt[1] - start[1];
    const L = Math.hypot(dx, dy) || 1;
    const back = 320;                       // 房间半宽 200 + 余量
    const cand = [start[0] - (dx / L) * back, start[1] - (dy / L) * back];
    startRoomCenter = inRegion(cand) ? cand : [start[0], start[1]];
  }
  const startZ = H(startRoomCenter[0], startRoomCenter[1]) + 32;
  doc.entity("info_player_start", { origin: \`\${r2(startRoomCenter[0])} \${r2(startRoomCenter[1])} \${r2(startZ)}\`, angles: "0 0 0" });`);

// 3) 起点/终点安全屋用房间中心
rep(`    // 终点安全屋（压到建筑里就不建，避免安全屋和楼互相穿模）
    const endP = rp[rp.length - 1];
    if (!occAt(endP[0], endP[1], 300)) shed(endP[0], endP[1]);
    else stats.shedSkipped = (stats.shedSkipped || 0) + 1;`,
`    // 终点安全屋（同样后撤离开路中线，门朝路；压到建筑里就不建）
    const endP = rp[rp.length - 1];
    {
      const prev = rp[rp.length - 2] || endP;
      const dx = endP[0] - prev[0], dy = endP[1] - prev[1];
      const L = Math.hypot(dx, dy) || 1;
      const cand = [endP[0] + (dx / L) * 320, endP[1] + (dy / L) * 320];
      endRoomCenter = inRegion(cand) ? cand : [endP[0], endP[1]];
    }
    if (!occAt(endRoomCenter[0], endRoomCenter[1], 300)) shed(endRoomCenter[0], endRoomCenter[1]);
    else stats.shedSkipped = (stats.shedSkipped || 0) + 1;`);

rep(`    if (!occAt(start[0], start[1], 300)) shed(start[0], start[1]);`,
    `    if (!occAt(startRoomCenter[0], startRoomCenter[1], 300)) shed(startRoomCenter[0], startRoomCenter[1]);`);

fs.writeFileSync(p, t);
console.log("patched:", n);
