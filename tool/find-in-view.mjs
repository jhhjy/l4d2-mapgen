import { readFileSync } from "node:fs";
const t = readFileSync("maps/xian_8548.vmf", "utf8");
const cam = { x: 4078.42, y: -152.71, z: 466.04 + 64, yaw: (123.1 * Math.PI) / 180, fov: (90 * Math.PI) / 180 };
const dx = Math.cos(cam.yaw), dy = Math.sin(cam.yaw);

function solidBlocks() {
  const out = [];
  let idx = 0;
  while ((idx = t.indexOf("solid", idx)) >= 0) {
    const b = t.indexOf("{", idx);
    if (b < 0) break;
    let d = 0, e = b;
    for (; e < t.length; e++) { if (t[e] === "{") d++; else if (t[e] === "}") { d--; if (d === 0) break; } }
    out.push({ text: t.slice(idx, e + 1), start: idx });
    idx = e + 1;
  }
  return out;
}
const hits = [];
for (const s of solidBlocks()) {
  const idm = s.text.match(/"id"\s+"(\d+)"/);
  const pts = [...s.text.matchAll(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/g)].map((m) => [+m[1], +m[2], +m[3]]);
  if (!pts.length) continue;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
  const cx = (Math.min(...xs) + Math.max(...xs)) / 2, cy = (Math.min(...ys) + Math.max(...ys)) / 2, cz = (Math.min(...zs) + Math.max(...zs)) / 2;
  const vx = cx - cam.x, vy = cy - cam.y, vz = cz - cam.z;
  const dist = Math.hypot(vx, vy, vz);
  if (dist < 8 || dist > 5000) continue;
  const ang = Math.acos(Math.max(-1, Math.min(1, (vx * dx + vy * dy) / (Math.hypot(vx, vy) || 1))));
  if (ang > cam.fov / 2 + 0.25) continue;
  const mats = [...new Set([...s.text.matchAll(/"material"\s+"([^"]+)"/g)].map((m) => m[1]))];
  hits.push({ id: idm ? idm[1] : "?", dist: Math.round(dist), ang: +(ang * 180 / Math.PI).toFixed(1), bbox: [Math.min(...xs), Math.min(...ys), Math.min(...zs), Math.max(...xs), Math.max(...ys), Math.max(...zs)].map((v) => Math.round(v)), mats });
}
hits.sort((a, b) => a.dist - b.dist);
for (const h of hits.slice(0, 30)) console.log(h.id, "dist", h.dist, "ang", h.ang, "bbox", h.bbox.join(","), "|", h.mats.join(","));
console.log("total in view", hits.length);
