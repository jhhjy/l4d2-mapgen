import { readFileSync } from "node:fs";
const t = readFileSync("maps/xian_8548.vmf", "utf8");
const ents = t.split(/\nentity\n/).slice(1);
for (const e of ents) {
  const cls = (e.match(/"classname"\s+"([^"]+)"/) || [])[1] || "";
  if (!/brush|func_|prop_|rope|decal|overlay|sprite|light|env_/.test(cls)) continue;
  const pts = [...e.matchAll(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g)].map((m) => [+m[1], +m[2], +m[3]]);
  const origin = (e.match(/"origin"\s+"([-\d.]+) ([-\d.]+) ([-\d.]+)"/) || []).slice(1).map(Number);
  let bb;
  if (pts.length) {
    const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
    bb = [Math.min(...xs), Math.min(...ys), Math.min(...zs), Math.max(...xs), Math.max(...ys), Math.max(...zs)].map((v) => Math.round(v));
  } else if (origin.length === 3) bb = [origin[0], origin[1], origin[2]];
  if (!bb) continue;
  const cx = (bb[0] + (bb[3] ?? bb[0])) / 2, cy = (bb[1] + (bb[4] ?? bb[1])) / 2;
  if (Math.hypot(cx - 4078, cy - -153) > 1200) continue;
  const mats = [...new Set([...e.matchAll(/"material"\s+"([^"]+)"/g)].map((m) => m[1]))];
  const model = (e.match(/"model"\s+"([^"]+)"/) || [])[1] || "";
  console.log(cls, "|", bb.join(","), "|", model, "|", mats.join(","), "|", (e.match(/"targetname"\s+"([^"]+)"/) || [])[1] || "");
}
