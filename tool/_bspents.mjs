import { readFileSync } from "node:fs";
const p = process.argv[2];
const b = readFileSync(p);
const version = b.readUInt32LE(0);
const off = b.readUInt32LE(4), len = b.readUInt32LE(8);
const txt = b.subarray(off, off + len).toString("latin1");
console.log(p, "version", version, "entsLen", len, "has sky_camera", txt.includes("sky_camera"));
const m = txt.match(/"skyname"\s+"([^"]+)"/);
console.log("skyname", m && m[1]);
