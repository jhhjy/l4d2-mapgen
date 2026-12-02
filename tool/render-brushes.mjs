import { readFileSync, writeFileSync } from "node:fs";
import { deflateSync } from "node:zlib";

const t = readFileSync("maps/xian_8548.vmf", "utf8");
const W = 640, H = 360;
const cam = { x: 4078.42, y: -152.71, z: 466.04 + 64, yaw: (123.1 * Math.PI) / 180, pitch: 0, fov: (90 * Math.PI) / 180 };
const f = 1 / Math.tan(cam.fov / 2);
const cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw);

function solids() {
  const out = []; let idx = 0;
  while ((idx = t.indexOf("solid", idx)) >= 0) {
    const b = t.indexOf("{", idx); if (b < 0) break;
    let d = 0, e = b;
    for (; e < t.length; e++) { if (t[e] === "{") d++; else if (t[e] === "}") { d--; if (d === 0) break; } }
    out.push(t.slice(idx, e + 1)); idx = e + 1;
  }
  return out;
}
const zbuf = new Float32Array(W * H).fill(Infinity);
const img = Buffer.alloc(W * H * 3, 0);
const legend = [];
function colorFor(id) {
  let h = 0; for (const ch of id) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return [40 + (h & 255) % 200, 40 + ((h >> 8) & 255) % 200, 40 + ((h >> 16) & 255) % 200];
}
function project(x, y, z) {
  const dx = x - cam.x, dy = y - cam.y, dz = z - cam.z;
  const x2 = dx * cy + dy * sy;
  const y2 = -dx * sy + dy * cy;
  if (x2 <= 1) return null;
  const sx = (W / 2) + (y2 / x2) * f * (H / 2);
  const sY = (H / 2) - (dz / x2) * f * (H / 2);
  return [sx, sY, x2];
}
function tri(p0, p1, p2, id) {
  const a = project(...p0), b = project(...p1), c = project(...p2);
  if (!a || !b || !c) return;
  const minX = Math.max(0, Math.floor(Math.min(a[0], b[0], c[0]))), maxX = Math.min(W - 1, Math.ceil(Math.max(a[0], b[0], c[0])));
  const minY = Math.max(0, Math.floor(Math.min(a[1], b[1], c[1]))), maxY = Math.min(H - 1, Math.ceil(Math.max(a[1], b[1], c[1])));
  const den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]);
  if (Math.abs(den) < 1e-6) return;
  const col = colorFor(id);
  for (let y = minY; y <= maxY; y++) for (let x = minX; x <= maxX; x++) {
    const l1 = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / den;
    const l2 = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / den;
    const l3 = 1 - l1 - l2;
    if (l1 < 0 || l2 < 0 || l3 < 0) continue;
    const z = l1 * a[2] + l2 * b[2] + l3 * c[2];
    const p = y * W + x;
    if (z < zbuf[p]) { zbuf[p] = z; img[p * 3] = col[0]; img[p * 3 + 1] = col[1]; img[p * 3 + 2] = col[2]; }
  }
}
for (const s of solids()) {
  const id = (s.match(/"id"\s+"(\d+)"/) || [])[1] || "?";
  const mats = [...new Set([...s.matchAll(/"material"\s+"([^"]+)"/g)].map((m) => m[1]))];
  const faces = [...s.matchAll(/"plane"\s+"\(([^)]+)\)\s+\(([^)]+)\)\s+\(([^)]+)\)"/g)];
  let used = false;
  for (const fm of faces) {
    const p = [fm[1], fm[2], fm[3]].map((v) => v.trim().split(/\s+/).map(Number));
    tri(p[0], p[1], p[2], id); used = true;
  }
  if (used) legend.push({ id, mats });
}
// PNG
const raw = Buffer.alloc((W * 3 + 1) * H);
for (let y = 0; y < H; y++) { raw[y * (W * 3 + 1)] = 0; img.copy(raw, y * (W * 3 + 1) + 1, y * W * 3, (y + 1) * W * 3); }
const crcTable = []; for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; crcTable[n] = c >>> 0; }
function crc(buf) { let c = 0xffffffff; for (const b of buf) c = crcTable[(c ^ b) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }
function chunk(type, data) { const len = Buffer.alloc(4); len.writeUInt32BE(data.length); const td = Buffer.concat([Buffer.from(type), data]); const c = Buffer.alloc(4); c.writeUInt32BE(crc(td)); return Buffer.concat([len, td, c]); }
const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(W, 0); ihdr.writeUInt32BE(H, 4); ihdr[8] = 8; ihdr[9] = 2;
writeFileSync("maps/overviews/xian_brush_colors.png", Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ihdr), chunk("IDAT", deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]));
writeFileSync("maps/overviews/xian_brush_colors.json", JSON.stringify(legend, null, 2));
console.log("brushes", legend.length, "img maps/overviews/xian_brush_colors.png");
