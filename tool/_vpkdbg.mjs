import { readFileSync } from "node:fs";
import { listVpk } from "./lib/vpk.mjs";
const p = process.argv[2];
const { entries, version, treeSize } = listVpk(p);
const b = readFileSync(p);
const find = (s) => b.indexOf(Buffer.from(s, "latin1"));
console.log("file", p, "size", b.length, "treeSize", treeSize, "12+tree", 12 + treeSize, "v2+tree", 28 + treeSize);
console.log("AddonInfo at", find('"AddonInfo"'), " mission at", find('"mission"'), " VBSP at", find("VBSP"));
for (const e of entries.slice(0, 8)) console.log(e.path, "off", e.offset, "len", e.length);
