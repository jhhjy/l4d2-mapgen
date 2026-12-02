const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
if (t.includes("连通性自检")) { console.log("already"); process.exit(0); }

const anchor = "  // —— 世界坐标安全检查：Source 世界是 ±16384，超出的笔刷/实体会让 vbsp 直接失败 ——";
const lines = [
  "  // —— 连通性自检：起点→终点必须走得到，杜绝死路 ——",
  "  if (startRoomCenter && endRoomCenter) {",
  "    const step = Math.max(128, Math.round(u(4)));",
  "    const x0 = RECT[0], y0 = RECT[1];",
  "    const nxg = Math.floor((RECT[2] - RECT[0]) / step) + 1;",
  "    const nyg = Math.floor((RECT[3] - RECT[1]) / step) + 1;",
  "    const passable = (ix, iy) => {",
  "      const x = x0 + ix * step, y = y0 + iy * step;",
  "      return inRegion([x, y]) && !obstacles.some(([a, b, c, d]) => x >= a - 16 && x <= c + 16 && y >= b - 16 && y <= d + 16);",
  "    };",
  "    const toIdx = (pt) => [Math.round((pt[0] - x0) / step), Math.round((pt[1] - y0) / step)];",
  "    const [sxI, syI] = toIdx(startRoomCenter);",
  "    const [exI, eyI] = toIdx(endRoomCenter);",
  "    const seen = new Set();",
  "    const q = [[sxI, syI]];",
  "    seen.add(sxI + ',' + syI);",
  "    let reached = false;",
  "    while (q.length) {",
  "      const [cx2, cy2] = q.pop();",
  "      if (Math.abs(cx2 - exI) <= 1 && Math.abs(cy2 - eyI) <= 1) { reached = true; break; }",
  "      for (const [dx2, dy2] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {",
  "        const ax2 = cx2 + dx2, ay2 = cy2 + dy2;",
  "        if (ax2 < 0 || ay2 < 0 || ax2 >= nxg || ay2 >= nyg) continue;",
  "        const k = ax2 + ',' + ay2;",
  "        if (seen.has(k) || !passable(ax2, ay2)) continue;",
  "        seen.add(k);",
  "        q.push([ax2, ay2]);",
  "      }",
  "    }",
  "    stats.routeConnected = reached;",
  "    stats.routeWalkCells = seen.size;",
  "    log(reached ? `路线连通性：起点→终点走得到（可行走格 ${seen.size} 个）` : \"⚠ 路线不连通：起点到终点被挡住，检查建筑是否压住了通道\");",
  "  }",
  "",
];
t = t.replace(anchor, lines.join("\n") + anchor);
fs.writeFileSync(p, t);
console.log("connectivity check added");
