import { readFileSync } from "node:fs";
const t = readFileSync("maps/xian_diag2.vmf", "utf8");
const parts = t.split(/\nentity\n/).slice(1);
const sx = 4078.42, sy = -152.71;
for (const e of parts) {
  const m = e.match(/"origin"\s+"([-\d.]+) ([-\d.]+) ([-\d.]+)"/);
  if (!m) continue;
  const x = +m[1], y = +m[2];
  if (Math.hypot(x - sx, y - sy) < 1200) {
    const cls = (e.match(/"classname"\s+"([^"]+)"/) || [])[1];
    const mdl = (e.match(/"model"\s+"([^"]+)"/) || [])[1];
    console.log(cls, mdl || "", Math.round(x), Math.round(y));
  }
}


