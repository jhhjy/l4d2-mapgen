import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const marker = "          stats.floors = (stats.floors || 0) + 1;";
if (!s.includes("第68批：上层外墙")) {
  const add = marker + `
          // 第68批：上层外墙 + 顶板（之前只有楼板，上层是敞开的）
          {
            const _wt = 12;
            const _c2x = inner.reduce((a, q) => a + q[0], 0) / inner.length;
            const _c2y = inner.reduce((a, q) => a + q[1], 0) / inner.length;
            for (let _ei = 0; _ei < inner.length; _ei++) {
              const _A = inner[_ei], _B = inner[(_ei + 1) % inner.length];
              const _dx = _B[0] - _A[0], _dy = _B[1] - _A[1];
              const _L = Math.hypot(_dx, _dy);
              if (_L < 8) continue;
              let _nx = -_dy / _L, _ny = _dx / _L;
              const _mx = (_A[0] + _B[0]) / 2, _my = (_A[1] + _B[1]) / 2;
              if ((_c2x - _mx) * _nx + (_c2y - _my) * _ny < 0) { _nx = -_nx; _ny = -_ny; }
              const _q = ensureCCW([
                [_A[0], _A[1]], [_B[0], _B[1]],
                [_B[0] + _nx * _wt, _B[1] + _ny * _wt],
                [_A[0] + _nx * _wt, _A[1] + _ny * _wt],
              ]);
              doc.prism(_q, z + 16, z + storyH, { top: opt.materialWall, side: opt.materialWall, bottom: "TOOLS/TOOLSNODRAW" });
            }
            if (f === storyN) {
              doc.prism(inner, z + storyH, z + storyH + 16, innerMats);
            }
            stats.upperWalls = (stats.upperWalls || 0) + 1;
          }
`;
  s = s.replace(marker, add);
  writeFileSync(p, s, "utf8");
  console.log("inserted upper walls");
} else console.log("already");
