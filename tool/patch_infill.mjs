import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const marker = "    // 每个广场旁 0~N 栋楼";
if (!s.includes("城市加密填充")) {
  const add = `    // 城市加密填充：在空地按街区网格补住宅/商铺，提高密度
    {
      let _infill = 0;
      const _step = 520;
      for (let _gx = Math.min(...collected.map(c => Math.min(...c.poly.map(q => q[0])))) + 300;
           _gx < Math.max(...collected.map(c => Math.max(...c.poly.map(q => q[0])))) - 300 && _infill < 140;
           _gx += _step) {
        for (let _gy = Math.min(...collected.map(c => Math.min(...c.poly.map(q => q[1])))) + 300;
             _gy < Math.max(...collected.map(c => Math.max(...c.poly.map(q => q[1])))) - 300 && _infill < 140;
             _gy += _step) {
          if (rng() < 0.25) continue;
          if (onRoad(_gx, _gy, 260)) continue;
          const _w = 300 + Math.floor(rng() * 4) * 64;
          const _d = 300 + Math.floor(rng() * 4) * 64;
          if (occAt2(_gx, _gy, Math.max(_w, _d) * 0.7)) continue;
          synthHouse(_gx, _gy, _w, _d, 0, 0);
          _infill++;
        }
      }
      stats.infillBuildings = _infill;
      log(\`城市加密：新增 \${_infill} 栋填充建筑\`);
    }

${marker}`;
  s = s.replace(marker, add);
  writeFileSync(p, s, "utf8");
  console.log("added infill");
} else console.log("infill exists");
