import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/lib/storm3d.mjs";
let s = readFileSync(p, "utf8");
s = s.replace(/\\n\s+\["OnTimer"/g, '\n    ["OnTimer"');
writeFileSync(p, s, "utf8");
console.log("fixed");
