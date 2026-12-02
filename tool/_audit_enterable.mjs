import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/space-audit.mjs";
let s = readFileSync(p, "utf8");
const anchor = 'const verticalEnts = entities.filter((e) => /func_elevator|func_simpleladder|func_ladder/.test(e.classname || "")).map((e) => originOf(e)).filter(Boolean);';
if (!s.includes("const isEnterable")) {
  s = s.replace(anchor, anchor + `
const interiorEnts = entities.filter((e) => /props_interiors|light/.test((e.model || "") + " " + (e.classname || ""))).map((e) => originOf(e)).filter(Boolean);
const isEnterable = (b) => doorRecs.some((d) => d.p[0] >= b.x0 - 250 && d.p[0] <= b.x1 + 250 && d.p[1] >= b.y0 - 250 && d.p[1] <= b.y1 + 250) || interiorEnts.some((p) => p[0] >= b.x0 && p[0] <= b.x1 && p[1] >= b.y0 && p[1] <= b.y1);`);
}
s = s.replace('  const hasDoor = doorRecs.some((d) => d.p[0] >= b.x0 - 250 && d.p[0] <= b.x1 + 250 && d.p[1] >= b.y0 - 250 && d.p[1] <= b.y1 + 250);\n  if (!hasDoor) continue;', '  if (!isEnterable(b)) continue;');
s = s.replace('for (const b of buildings) {\n  const nearRoad = roads.some((r) => distBox(b, r) < 2500);', 'for (const b of buildings) {\n  if (!isEnterable(b)) continue;\n  const nearRoad = roads.some((r) => distBox(b, r) < 2500);');
writeFileSync(p, s, "utf8");
console.log("patched enterable");
