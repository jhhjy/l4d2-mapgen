import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const marker1 = "        const innerFurn = shrink(0.8);       // 家具/物资用：离墙留一点余量";
if (!s.includes("// 第37批：一楼室内照明")) {
  const insert1 = [
    marker1,
    "        // 第37批：一楼室内照明 + 家具（之前只有上层才有灯/家具）",
    '        doc.entity("light", { origin: `${r2(cx2)} ${r2(cy2)} ${r2(bBase + gh - 48)}`, _light: "255 238 205 340", _distance: "760", _lightHDR: "-1 -1 -1 1" });',
    "        stats.groundInteriorLights = (stats.groundInteriorLights || 0) + 1;",
    "        {",
    '          const _gp = ["models/props_interiors/chair01.mdl", "models/props_interiors/small_cabinet.mdl", "models/props_interiors/bed.mdl"];',
    "          for (let _gi = 0; _gi < 3; _gi++) {",
    "            const _j = Math.floor(rng() * innerFurn.length) % innerFurn.length;",
    "            const _A = innerFurn[_j], _B = innerFurn[(_j + 1) % innerFurn.length];",
    "            const _t = 0.25 + rng() * 0.5;",
    "            const _x = _A[0] + (_B[0] - _A[0]) * _t, _y = _A[1] + (_B[1] - _A[1]) * _t;",
    "            doc.entity(propEntity(_gp[_gi]), { model: _gp[_gi], origin: `${r2(_x)} ${r2(_y)} ${r2(bBase + 2)}`, angles: `0 ${(rng() * 360).toFixed(0)} 0`, skin: \"0\", solid: \"6\" });",
    "            stats.groundFurniture = (stats.groundFurniture || 0) + 1;",
    "          }",
    "        }",
  ].join("\n");
  s = s.replace(marker1, insert1);
}
const marker2 = '          stats.stairs = (stats.stairs || 0) + 1;';
if (!s.includes("// 第37批：每层室内家具")) {
  const insert2 = [
    marker2,
    "          // 第37批：每层室内家具/杂物（每层 3 件，贴墙或靠角）",
    "          {",
    '            const _fp = ["models/props_interiors/chair01.mdl", "models/props_interiors/small_cabinet.mdl", "models/props_interiors/bed.mdl"];',
    "            for (let _fi = 0; _fi < 3; _fi++) {",
    "              const _j2 = Math.floor(rng() * innerFurn.length) % innerFurn.length;",
    "              const _A2 = innerFurn[_j2], _B2 = innerFurn[(_j2 + 1) % innerFurn.length];",
    "              const _t2 = 0.15 + rng() * 0.7;",
    "              const _x2 = _A2[0] + (_B2[0] - _A2[0]) * _t2, _y2 = _A2[1] + (_B2[1] - _A2[1]) * _t2;",
    "              const _mdl2 = _fp[Math.floor(rng() * _fp.length) % _fp.length];",
    "              doc.entity(propEntity(_mdl2), { model: _mdl2, origin: `${r2(_x2)} ${r2(_y2)} ${r2(z + 16)}`, angles: `0 ${(rng() * 360).toFixed(0)} 0`, skin: \"0\", solid: \"6\" });",
    "              stats.floorFurniture = (stats.floorFurniture || 0) + 1;",
    "            }",
    "          }",
  ].join("\n");
  s = s.replace(marker2, insert2);
}
writeFileSync(p, s, "utf8");
console.log("interior patch applied");

