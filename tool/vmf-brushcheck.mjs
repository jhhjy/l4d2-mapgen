// temp: convex brush validity checker (Hammer-like): vertices from plane triples, face support, volume
import { readFileSync } from "node:fs";

const file = process.argv[2];
const lines = readFileSync(process.argv[2], "utf8").split(/\r?\n/);

const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const len = (a) => Math.hypot(a[0], a[1], a[2]);

let solidIdx = 0;
const bad = [];
let cur = null;
let depth = 0;

function finish() {
  if (!cur) return;
  const { planes, mats, id } = cur;
  solidIdx++;
  if (planes.length < 4) { bad.push({ solidIdx, id, faces: planes.length, why: "lt4faces", mats }); return; }
  // vertices = triple-plane intersections inside all planes
  const verts = [];
  const n = planes.length;
  for (let a = 0; a < n - 2; a++) for (let b = a + 1; b < n - 1; b++) for (let c = b + 1; c < n; c++) {
    const A = planes[a], B = planes[b], C = planes[c];
    // solve [nA;nB;nC] x = [dA;dB;dC]
    const det =
      A.n[0] * (B.n[1] * C.n[2] - B.n[2] * C.n[1]) -
      A.n[1] * (B.n[0] * C.n[2] - B.n[2] * C.n[0]) +
      A.n[2] * (B.n[0] * C.n[1] - B.n[1] * C.n[0]);
    if (Math.abs(det) < 1e-6) continue;
    const x = [
      (A.d * (B.n[1] * C.n[2] - B.n[2] * C.n[1]) - A.n[1] * (B.d * C.n[2] - B.n[2] * C.d) + A.n[2] * (B.d * C.n[1] - B.n[1] * C.d)) / det,
      (A.n[0] * (B.d * C.n[2] - B.n[2] * C.d) - A.d * (B.n[0] * C.n[2] - B.n[2] * C.n[0]) + A.n[2] * (B.n[0] * C.d - B.d * C.n[0])) / det,
      (A.n[0] * (B.n[1] * C.d - B.d * C.n[1]) - A.n[1] * (B.n[0] * C.d - B.d * C.n[0]) + A.d * (B.n[0] * C.n[1] - B.n[1] * C.n[0])) / det,
    ];
    let ok = true;
    for (const P of planes) if (dot(P.n, x) < P.d - 0.08) { ok = false; break; }
    if (!ok) continue;
    if (!verts.some((v) => Math.hypot(v[0] - x[0], v[1] - x[1], v[2] - x[2]) < 0.05)) verts.push(x);
  }
  if (verts.length < 4) { bad.push({ solidIdx, id, faces: n, verts: verts.length, why: "lt4verts", mats }); return; }
  // each face must contain at least 3 vertices on it
  for (const P of planes) {
    let cnt = 0;
    for (const v of verts) if (Math.abs(dot(P.n, v) - P.d) < 0.08) cnt++;
    if (cnt < 3) { bad.push({ solidIdx, id, faces: n, verts: verts.length, why: "faceWithout3", mats }); return; }
  }
  // bbox volume
  const xs = verts.map((v) => v[0]), ys = verts.map((v) => v[1]), zs = verts.map((v) => v[2]);
  const dx = Math.max(...xs) - Math.min(...xs), dy = Math.max(...ys) - Math.min(...ys), dz = Math.max(...zs) - Math.min(...zs);
  if (dx * dy * dz < 1) { bad.push({ solidIdx, id, why: "volume0", mats }); return; }
}
const ctx = () => cur?.context || "world";

for (let i = 0; i < lines.length; i++) {
  const t = lines[i].trim();
  if (t === "func_detail") { /* context marker appears before its solids */ }
  if (t === "solid") {
    cur = { planes: [], mats: [], id: null };
    let d = 0;
    let j = i;
    for (; j < lines.length; j++) {
      const lt = lines[j].trim();
      if (lt.startsWith('"id"') && cur.id === null) cur.id = lt.split('"')[3];
      if (lt.startsWith('"material"')) cur.mats.push(lt.split('"')[3]);
      if (lt.startsWith('"plane"')) {
        const m = lt.match(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\) \(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/);
        if (m) {
          const p1 = [Number(m[1]), Number(m[2]), Number(m[3])];
          const p2 = [Number(m[4]), Number(m[5]), Number(m[6])];
          const p3 = [Number(m[7]), Number(m[8]), Number(m[9])];
          const nn = cross(sub(p2, p1), sub(p3, p1));
          const L = len(nn);
          if (L < 1e-6) { cur.planes.push({ degenerate: true, n: [0, 0, 1], d: 0 }); }
          else {
            const nrm = [nn[0] / L, nn[1] / L, nn[2] / L];
            cur.planes.push({ n: nrm, d: dot(nrm, p1) });
          }
        }
      }
      for (const ch of lines[j]) { if (ch === "{") d++; else if (ch === "}") d--; }
      if (j > i && d <= 0) break;
    }
    i = j;
    finish();
    cur = null;
  }
}
console.log(JSON.stringify(bad.slice(0, 60)));
console.log("badSolids=" + bad.length + " totalSolids=" + solidIdx);
