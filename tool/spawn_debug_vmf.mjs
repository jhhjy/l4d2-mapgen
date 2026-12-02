import { readFileSync, writeFileSync } from "node:fs";
const t = readFileSync("maps/xian_8548.vmf", "utf8");
const region = { x0: 3400, x1: 4700, y0: -900, y1: 900, z0: 380, z1: 800 };
function blocks() {
  const out = [];
  let idx = 0;
  while ((idx = t.indexOf("solid", idx)) >= 0) {
    const b = t.indexOf("{", idx);
    if (b < 0) break;
    let d = 0, e = b;
    for (; e < t.length; e++) { if (t[e] === "{") d++; else if (t[e] === "}") { d--; if (d === 0) break; } }
    out.push(t.slice(idx, e + 1));
    idx = e + 1;
  }
  return out;
}
const keep = [];
for (const s of blocks()) {
  const pts = [...s.matchAll(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g)].map((m) => [+m[1], +m[2], +m[3]]);
  if (!pts.length) continue;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
  const bx0 = Math.min(...xs), bx1 = Math.max(...xs), by0 = Math.min(...ys), by1 = Math.max(...ys), bz0 = Math.min(...zs), bz1 = Math.max(...zs);
  if (bx1 < region.x0 || bx0 > region.x1 || by1 < region.y0 || by0 > region.y1 || bz1 < region.z0 || bz0 > region.z1) continue;
  keep.push(s);
}
const vmf = `versioninfo
{
	"editorversion" "400"
	"editorbuild" "8860"
	"mapversion" "1"
	"formatversion" "100"
	"prefab" "0"
}
visgroups
{
}
viewsettings
{
	"bSnapToGrid" "1"
	"bShowGrid" "1"
	"bShowLogicalGrid" "0"
	"nGridSpacing" "64"
	"bShow3DGrid" "0"
}
world
{
	"id" "1"
	"classname" "worldspawn"
	"skyname" "sky_l4d_c1_1_hdr"
${keep.join("\n")}
}
`;
writeFileSync("maps/xian_spawn_debug.vmf", vmf, "utf8");
console.log("kept", keep.length, "solids", vmf.length, "bytes");
