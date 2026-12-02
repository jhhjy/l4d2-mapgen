import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
s = s.replace("_n < 0", "_n < 60");
const old = '          doc.box(_x - _w / 2, _y - _d / 2, _g - 8, _x + _w / 2, _y + _d / 2, _g + _h, mats);';
if (!s.includes("const _shell =")) {
  const neu = `          const _x0 = _x - _w / 2, _x1 = _x + _w / 2, _y0 = _y - _d / 2, _y1 = _y + _d / 2;
          const _shell = { top: "coord2map/roof", side: _mat, bottom: "coord2map/facade_concrete" };
          doc.box(_x0, _y0, _g - 8, _x1, _y1, _g, { top: "coord2map/facade_concrete", side: _mat, bottom: TOOLS/TOOLSNODRAW });
          doc.box(_x0, _y0, _g + _h, _x1, _y1, _g + _h + 16, _shell);
          doc.box(_x0, _y0, _g, _x0 + 24, _y1, _g + _h, _shell);
          doc.box(_x1 - 24, _y0, _g, _x1, _y1, _g + _h, _shell);
          doc.box(_x0, _y0, _g, _x1, _y0 + 24, _g + _h, _shell);
          // 南墙留门洞，保证可进入
          doc.box(_x0, _y1 - 24, _g, _x - 80, _y1, _g + _h, _shell);
          doc.box(_x + 80, _y1 - 24, _g, _x1, _y1, _g + _h, _shell);
          doc.box(_x - 80, _y1 - 24, _g + 176, _x + 80, _y1, _g + _h, _shell);`;
  if (!s.includes(old)) throw new Error("density box marker missing");
  s = s.replace(old, neu);
  writeFileSync(p, s, "utf8");
  console.log("hollow density buildings");
} else console.log("exists");

