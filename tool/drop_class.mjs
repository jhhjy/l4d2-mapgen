import { readFileSync, writeFileSync } from "node:fs";
const p = process.argv[2], cls = process.argv[3];
let s = readFileSync(p, "utf8");
let n = 0;
s = s.replace(/entity\s*\{[^{}]*\}/g, (b) => {
  const m = b.match(/"classname"\s+"([^"]+)"/);
  if (m && m[1] === cls) { n++; return ""; }
  return b;
});
writeFileSync(p, s, "utf8");
console.log("removed", n, cls);
