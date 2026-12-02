import { readFileSync, writeFileSync } from "node:fs";
const p = process.argv[2];
const keep = new Set(process.argv.slice(3));
let s = readFileSync(p, "utf8");
let removed = 0;
s = s.replace(/entity\s*\{[^{}]*\}/g, (block) => {
  const m = block.match(/"classname"\s+"([^"]+)"/);
  if (!m) return block;
  if (keep.has(m[1])) return block;
  removed++;
  return "";
});
writeFileSync(p, s, "utf8");
console.log("removed", removed);
