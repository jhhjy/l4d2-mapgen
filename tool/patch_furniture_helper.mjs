import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
if (!s.includes("function furnishTheme")) {
  const helper = `function furnishTheme(doc, poly, z, theme, rng) {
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
}
`;
  s = s.replace("const propEntity =", helper + "const propEntity =");
  writeFileSync(p, s, "utf8");
  console.log("inserted helper");
} else console.log("helper exists");
