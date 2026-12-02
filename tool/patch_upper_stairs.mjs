import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
const lines = readFileSync(p, "utf8").split(/\r?\n/);
const i = lines.findIndex(l => l.includes("stats.stairs = (stats.stairs || 0) + 1;"));
if (i < 0) throw new Error("stairs marker missing");
if (!lines.some(l => l.includes("上层楼梯段"))) {
  const add = `          // 上层楼梯段：每层在楼梯井内补 9 级，接上一层楼板
          if (f > 1) {
            const _nS = 9;
            const _z0 = z - storyH + 16, _z1 = z + 16;
            const _rise = (_z1 - _z0) / _nS;
            const _run = Math.min(32, Math.floor(holeLen / _nS));
            const _wHalf = 64;
            for (let s = 0; s < _nS; s++) {
              if (runAlongY) {
                const _yy = (f % 2 === 0) ? holeY0 + s * _run : holeY1 - (s + 1) * _run;
                doc.box(holeX0 + (holeLen - 128) / 2, _yy, _z0 + s * _rise, holeX0 + (holeLen + 128) / 2, _yy + _run, _z0 + (s + 1) * _rise, stairMats);
              } else {
                const _xx = (f % 2 === 0) ? holeX0 + s * _run : holeX1 - (s + 1) * _run;
                doc.box(_xx, holeY0 + (holeLen - 128) / 2, _z0 + s * _rise, _xx + _run, holeY0 + (holeLen + 128) / 2, _z0 + (s + 1) * _rise, stairMats);
              }
            }
            stats.upperStairs = (stats.upperStairs || 0) + 1;
          }`;
  lines.splice(i + 1, 0, ...add.split("\n"));
  writeFileSync(p, lines.join("\n"), "utf8");
  console.log("upper stairs added");
} else console.log("exists");
