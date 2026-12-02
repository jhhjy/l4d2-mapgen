import { readFileSync } from "node:fs";
const txt = readFileSync("maps/xian_8548.vmf", "utf8");
const lines = txt.split(/\r?\n/);
const ents = [];
for (let i = 0; i < lines.length; i++) {
  if (lines[i].trim() !== "entity") continue;
  let d = 0, k = i; const kv = {}; let cls = null;
  for (; k < lines.length; k++) {
    const t = lines[k].trim();
    if (t.startsWith('"classname"')) cls = t.split('"')[3];
    else { const m = t.match(/^"([^"]+)"\s+"([^"]*)"/); if (m && !/^"(id|plane|material|uaxis|vaxis|rotation|lightmapscale|smoothing_groups|editor|color|visgroupshown|visgroupautoshown|logicalpos)"/.test(t) && !t.includes("(")) kv[m[1]] = m[2]; }
    for (const ch of lines[k]) { if (ch === "{") d++; else if (ch === "}") d--; }
    if (k > i && d <= 0) break;
  }
  i = k; if (cls) ents.push({ cls, kv });
}
const doors = ents.filter((e) => /func_door_rotating|prop_door_rotating/.test(e.cls));
console.log("door entities:", doors.length, "func:", doors.filter(d=>d.cls==="func_door_rotating").length, "prop:", doors.filter(d=>d.cls==="prop_door_rotating").length);
for (const [i, d] of doors.slice(0, 20).entries()) {
  console.log(`#${i + 1} ${d.cls} origin=${d.kv.origin || "?"} angles=${d.kv.angles || "?"} model=${d.kv.model || "-"} target=${d.kv.targetname || "-"}`);
}
// stair step boxes: material sidewalk_tile top + facade concrete side
const solids = [];
for (let i = 0; i < lines.length; i++) {
  if (lines[i].trim() !== "solid") continue;
  let d = 0, k = i; const mats = [], pts = [];
  for (; k < lines.length; k++) {
    const t = lines[k].trim();
    if (t.startsWith('"material"')) mats.push(t.split('"')[3]);
    if (t.startsWith('"plane"')) { const m = t.match(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/); if (m) pts.push([+m[1], +m[2], +m[3]]); }
    for (const ch of lines[k]) { if (ch === "{") d++; else if (ch === "}") d--; }
    if (k > i && d <= 0) break;
  }
  i = k; if (pts.length < 4) continue;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
  solids.push({ mats, x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys), z0: Math.min(...zs), z1: Math.max(...zs) });
}
const steps = solids.filter((s) => s.mats.some((m) => /sidewalk_tile/.test(m)) && s.mats.some((m) => /facade_concrete/.test(m)));
console.log("stair step solids:", steps.length);
steps.sort((a, b) => a.z0 - b.z0);
for (const [i, s] of steps.slice(0, 15).entries()) {
  console.log(`step#${i + 1} z=${s.z0.toFixed(0)}..${s.z1.toFixed(0)} xy=(${s.x0.toFixed(0)},${s.y0.toFixed(0)})-(${s.x1.toFixed(0)},${s.y1.toFixed(0)})`);
}
