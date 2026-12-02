import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
s = s.replace("const USE_CUSTOM_STAIRS = false;", "const USE_CUSTOM_STAIRS = true;");
s = s.replace('}, [tx, ty, topZ - 384, x1, y1, topZ], "TOOLS/TOOLSNODRAW");', '}, [tx, ty, topZ - 4096, x1, y1, topZ], "TOOLS/TOOLSNODRAW");');
writeFileSync(p, s, "utf8");
console.log("patched stairs + rain height");
