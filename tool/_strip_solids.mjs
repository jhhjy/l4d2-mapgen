import { readFileSync, writeFileSync } from "node:fs";
let t = readFileSync("maps/xian_8548.vmf", "utf8");
// 删除所有 solid { ... } 块（world 和 brush entity 的几何）
let out = "", i = 0;
while (i < t.length) {
  const m = t.slice(i).match(/\bsolid\s*\{/);
  if (!m) { out += t.slice(i); break; }
  const start = i + m.index;
  out += t.slice(i, start);
  const brace = t.indexOf("{", start);
  let d = 0, e = brace;
  for (; e < t.length; e++) { if (t[e] === "{") d++; else if (t[e] === "}") { d--; if (d === 0) break; } }
  i = e + 1;
}
writeFileSync("maps/xian_strip.vmf", out, "utf8");
console.log("solids removed, size", out.length);
