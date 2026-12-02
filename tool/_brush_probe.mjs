import { readFileSync } from "node:fs";
const b = readFileSync("D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/maps/c1m1_hotel.bsp");
const L = 12;
const lump = (i) => ({ ofs: b.readUInt32LE(L + i * 16), len: b.readUInt32LE(L + i * 16 + 4) });
const planes = lump(1), brushes = lump(18), sides = lump(19);
const planeCount = planes.len / 20;
function plane(i) {
  const o = planes.ofs + i * 20;
  return { n: [b.readFloatLE(o), b.readFloatLE(o + 4), b.readFloatLE(o + 8)], d: b.readFloatLE(o + 12) };
}
for (const idx of [1, 2, 5, 41, 42, 43]) {
  const bo = brushes.ofs + idx * 12;
  const first = b.readInt32LE(bo), num = b.readInt32LE(bo + 4);
  const pts = [];
  for (let s = 0; s < num; s++) {
    const so = sides.ofs + (first + s) * 8;
    const pn = b.readUInt16LE(so);
    if (pn >= planeCount) continue;
    const p = plane(pn);
    pts.push([p.n[0] * p.d, p.n[1] * p.d, p.n[2] * p.d]);
  }
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
  console.log(idx, "first", first, "num", num, "bbox", [Math.min(...xs), Math.min(...ys), Math.min(...zs), Math.max(...xs), Math.max(...ys), Math.max(...zs)].map((v) => Math.round(v)));
}
