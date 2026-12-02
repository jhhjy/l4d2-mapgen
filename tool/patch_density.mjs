import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const marker = '  prog(90, "放置出生点与光照");';
if (!s.includes("城市密度填充")) {
  const add = `  // 城市密度填充：在道路之间的空地补 4~8 层街区建筑（远景密度，不占用可玩室内）
  {
    let _n = 0;
    const _occ = (x, y, pad) => obstacles.some(([a, b, c, d]) => x >= a - pad && x <= c + pad && y >= b - pad && y <= d + pad);
    let _minX = Infinity, _maxX = -Infinity, _minY = Infinity, _maxY = -Infinity;
    for (const c of collected) for (const q of c.poly) {
      _minX = Math.min(_minX, q[0]); _maxX = Math.max(_maxX, q[0]);
      _minY = Math.min(_minY, q[1]); _maxY = Math.max(_maxY, q[1]);
    }
    if (Number.isFinite(_minX)) {
      const _step = 640;
      for (let _x = _minX + 220; _x < _maxX - 220 && _n < 180; _x += _step) {
        for (let _y = _minY + 220; _y < _maxY - 220 && _n < 180; _y += _step) {
          if (rng() < 0.2) continue;
          if (onRoad(_x, _y, 220)) continue;
          if (_occ(_x, _y, 220)) continue;
          const _w = 360 + Math.floor(rng() * 3) * 80;
          const _d = 360 + Math.floor(rng() * 3) * 80;
          const _g = H(_x, _y);
          const _floors = 4 + Math.floor(rng() * 5);
          const _h = _floors * 144;
          const _mat = _floors >= 7 ? "coord2map/window_glass" : (rng() < 0.5 ? "coord2map/facade_tile" : "coord2map/facade_concrete");
          const mats = { top: "coord2map/roof", side: _mat, bottom: "TOOLS/TOOLSNODRAW" };
          doc.box(_x - _w / 2, _y - _d / 2, _g - 8, _x + _w / 2, _y + _d / 2, _g + _h, mats);
          obstacles.push([_x - _w / 2, _y - _d / 2, _x + _w / 2, _y + _d / 2]);
          _n++;
        }
      }
    }
    stats.densityBuildings = _n;
    log(\`城市密度填充：\${_n} 栋街区建筑\`);
  }

${marker}`;
  s = s.replace(marker, add);
  writeFileSync(p, s, "utf8");
  console.log("added density fill");
} else console.log("density exists");
