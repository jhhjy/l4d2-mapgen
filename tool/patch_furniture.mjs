import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");

// 1) 插入按主题摆放家具的 helper
const anchor = 'const propEntity = (mdl) => (isPhysicsOnly(mdl) ? "prop_physics" : "prop_static");';
const helper = `${anchor}
// 按房间主题沿墙摆放家具，避免随机撒在房间中央互相穿插
function furnishTheme(doc, poly, z, theme, rng) {
  const sets = theme === "bedroom"
    ? [ROOM_SETS.bedroom, ROOM_SETS.living, ROOM_SETS.kitchen]
    : [ROOM_SETS[theme] || ROOM_SETS.living];
  const cx = poly.reduce((a, q) => a + q[0], 0) / poly.length;
  const cy = poly.reduce((a, q) => a + q[1], 0) / poly.length;
  let n = 0;
  for (let si = 0; si < sets.length; si++) {
    const set = sets[si];
    for (let i = 0; i < Math.min(2, set.length); i++) {
      const ei = (si * 2 + i) % poly.length;
      const A = poly[ei], B = poly[(ei + 1) % poly.length];
      const t = i === 0 ? 0.28 : 0.72;
      const x = A[0] + (B[0] - A[0]) * t;
      const y = A[1] + (B[1] - A[1]) * t;
      const yaw = Math.atan2(cy - y, cx - x) * 180 / Math.PI;
      const mdl = set[i];
      doc.entity(propEntity(mdl), { model: mdl, origin: \`\${x.toFixed(1)} \${y.toFixed(1)} \${z}\`, angles: \`0 \${yaw.toFixed(0)} 0\`, skin: "0", solid: "6" });
      n++;
    }
  }
  return n;
}`;
if (!s.includes("function furnishTheme")) {
  s = s.replace(anchor, helper);
}

// 2) 一楼家具替换
const gOld = `          const _gp = ROOM_SETS[roomThemeFor(b.tags, levelsAt)] || ROOM_SETS.living;
          for (let _gi = 0; _gi < Math.min(2, _gp.length); _gi++) {
            const _j = Math.floor(rng() * innerFurn.length) % innerFurn.length;
            const _A = innerFurn[_j], _B = innerFurn[(_j + 1) % innerFurn.length];
            const _t = rng() < 0.5 ? 0.12 : 0.88;
            const _x = _A[0] + (_B[0] - _A[0]) * _t, _y = _A[1] + (_B[1] - _A[1]) * _t;
            doc.entity(propEntity(_gp[_gi]), { model: _gp[_gi], origin: \`\${r2(_x)} \${r2(_y)} \${r2(bBase + 2)}\`, angles: \`0 \${(rng() * 360).toFixed(0)} 0\`, skin: "0", solid: "6" });
            stats.groundFurniture = (stats.groundFurniture || 0) + 1;
          }`;
const gNew = `          stats.groundFurniture = (stats.groundFurniture || 0) + furnishTheme(doc, innerFurn, bBase + 2, roomThemeFor(b.tags, levelsAt), rng);`;
if (!s.includes("furnishTheme(doc, innerFurn, bBase + 2")) {
  if (!s.includes(gOld)) throw new Error("ground furniture block not found");
  s = s.replace(gOld, gNew);
}

// 3) 楼上家具替换
const fOld = `            const _fp = ROOM_SETS[roomThemeFor(b.tags, levelsAt + 1)] || ROOM_SETS.office;
            for (let _fi = 0; _fi < Math.min(2, _fp.length); _fi++) { const _mdl2 = _fp[_fi];
              const _j2 = Math.floor(rng() * innerFurn.length) % innerFurn.length;
              const _A2 = innerFurn[_j2], _B2 = innerFurn[(_j2 + 1) % innerFurn.length];
              const _t2 = rng() < 0.5 ? 0.12 : 0.88;
              const _x2 = _A2[0] + (_B2[0] - _A2[0]) * _t2, _y2 = _A2[1] + (_B2[1] - _A2[1]) * _t2;
              doc.entity(propEntity(_mdl2), { model: _mdl2, origin: \`\${r2(_x2)} \${r2(_y2)} \${r2(z + 16)}\`, angles: \`0 \${(rng() * 360).toFixed(0)} 0\`, skin: "0", solid: "6" });
              stats.floorFurniture = (stats.floorFurniture || 0) + 1;
            }`;
const fNew = `            stats.floorFurniture = (stats.floorFurniture || 0) + furnishTheme(doc, innerFurn, z + 16, roomThemeFor(b.tags, levelsAt + 1), rng);`;
if (!s.includes("furnishTheme(doc, innerFurn, z + 16")) {
  if (!s.includes(fOld)) throw new Error("floor furniture block not found");
  s = s.replace(fOld, fNew);
}

writeFileSync(p, s, "utf8");
console.log("patched themed furniture");
