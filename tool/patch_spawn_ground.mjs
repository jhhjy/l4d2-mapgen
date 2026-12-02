import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");

// 1) 出生点改到离城市中心最近的路线点，避免出生在城市外的空旷地
const oldRoute = '  if (routePts && routePts.length) start = [routePts[0][0], routePts[0][1]];';
const newRoute = `  if (routePts && routePts.length) {
    let _bp = routePts[0], _bd = Infinity;
    for (const _p of routePts) {
      const _d = Math.hypot(_p[0] - cx, _p[1] - cy);
      if (_d < _bd) { _bd = _d; _bp = _p; }
    }
    start = [_bp[0], _bp[1]];
  }`;
if (!s.includes(newRoute)) {
  if (!s.includes(oldRoute)) throw new Error("route start marker missing");
  s = s.replace(oldRoute, newRoute);
}

// 2) 地面默认不用生成器的棋盘人行道贴图，改用官方沥青
s = s.replace('if (args["material-ground"] === undefined) opt.materialGround = "coord2map/sidewalk_tile";',
  'if (args["material-ground"] === undefined) opt.materialGround = "concrete/blacktop_ext_01";');

writeFileSync(p, s, "utf8");
console.log("patched spawn center + ground");
