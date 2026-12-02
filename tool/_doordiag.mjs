import { readFileSync } from "node:fs";
const j = JSON.parse(readFileSync("maps/xian_8548.json", "utf8"));
const vmf = readFileSync("maps/xian_8548.vmf", "utf8");
const doors = [...vmf.matchAll(/"classname"\s+"prop_door_rotating"[\s\S]*?"origin"\s+"(-?[\d.]+) (-?[\d.]+) (-?[\d.]+)"[\s\S]*?"angles"\s+"0 (-?[\d.]+) 0"/g)];
const near = (x, y, poly) => {
  let best = Infinity, bd = null;
  for (let i = 0; i < poly.length; i++) {
    const a = poly[i], b = poly[(i + 1) % poly.length];
    const dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1;
    let t = ((x - a[0]) * dx + (y - a[1]) * dy) / (L * L);
    t = Math.max(0, Math.min(1, t));
    const d = Math.hypot(x - (a[0] + dx * t), y - (a[1] + dy * t));
    if (d < best) { best = d; bd = { ux: dx / L, uy: dy / L, d }; }
  }
  return bd;
};
const wrap = (a) => ((a % 360) + 540) % 360 - 180;
for (const m of doors.slice(0, 8)) {
  const x = +m[1], y = +m[2], yaw = +m[4];
  let best = null;
  for (const b of j.buildings || []) {
    const poly = b.poly || b;
    const e = near(x, y, poly);
    if (!best || e.d < best.d) best = { ...e, poly };
  }
  const nx = -best.uy, ny = best.ux;
  const inY = Math.atan2(ny, nx) * 180 / Math.PI;
  const outY = Math.atan2(-ny, -nx) * 180 / Math.PI;
  console.log(`door yaw=${yaw.toFixed(1)} inward=${inY.toFixed(1)} outward=${outY.toFixed(1)} diffIn=${wrap(yaw - inY).toFixed(1)} diffOut=${wrap(yaw - outY).toFixed(1)}`);
}
