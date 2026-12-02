import { readFileSync, writeFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
const dirs = process.argv.slice(2);
for (const dir of dirs) {
  for (const f of readdirSync(dir)) {
    if (!/\.vtf$/i.test(f)) continue;
    const p = join(dir, f);
    const b = readFileSync(p);
    if (b.toString("ascii", 0, 4) !== "VTF\0") continue;
    const major = b.readUInt32LE(4), minor = b.readUInt32LE(8), hdr = b.readUInt32LE(12);
    if (major === 7 && minor === 4 && hdr === 104) continue;
    const w = b.readUInt16LE(16), h = b.readUInt16LE(18), flags = b.readUInt32LE(20);
    const fmt = b.readUInt32LE(52), mips = b.readUInt8(56), depth = b.readUInt16LE(63);
    const data = b.subarray(hdr);
    const nh = Buffer.alloc(104);
    nh.write("VTF\0", 0, "ascii");
    nh.writeUInt32LE(7, 4); nh.writeUInt32LE(4, 8); nh.writeUInt32LE(104, 12);
    nh.writeUInt16LE(w, 16); nh.writeUInt16LE(h, 18); nh.writeUInt32LE(flags, 20);
    nh.writeUInt16LE(1, 24); nh.writeUInt16LE(0, 26);
    nh.writeFloatLE(1, 32); nh.writeFloatLE(1, 36); nh.writeFloatLE(1, 40);
    nh.writeFloatLE(1, 48); nh.writeUInt32LE(fmt, 52); nh.writeUInt8(mips, 56);
    nh.writeUInt32LE(0xffffffff, 57); nh.writeUInt8(0, 61); nh.writeUInt8(0, 62);
    nh.writeUInt16LE(depth || 1, 63); nh.writeUInt32LE(0, 68);
    // 数据区补到 104 对齐
    writeFileSync(p, Buffer.concat([nh, data]));
    console.log("fixed", f, `${w}x${h}`, "ver", major + "." + minor, "->7.4");
  }
}
