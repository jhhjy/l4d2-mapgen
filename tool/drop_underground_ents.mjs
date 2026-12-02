import { readFileSync, writeFileSync } from "node:fs";
const p = process.argv[2];
let s = readFileSync(p, "utf8");
let n = 0;
s = s.replace(/entity\s*\{[^{}]*\}/g, (b) => {
  const m = b.match(/"origin"\s+"[-\d.]+ [-\d.]+ ([-\d.]+)"/);
  if (m && Number(m[1]) < 0) { n++; return ""; }
  return b;
});
writeFileSync(p, s, "utf8");
console.log("removed", n);
