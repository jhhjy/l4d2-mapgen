import { readFileSync, writeFileSync } from "node:fs";
const t = readFileSync("reports/diescraper/vmf/l4d2_diescraper1_apartment_36.vmf", "utf8");
const out = [];
let idx = 0;
while ((idx = t.indexOf("entity", idx)) >= 0) {
  const b = t.indexOf("{", idx);
  if (b < 0) break;
  let d = 0, e = b;
  for (; e < t.length; e++) { if (t[e] === "{") d++; else if (t[e] === "}") { d--; if (d === 0) break; } }
  const block = t.slice(idx, e + 1);
  if (/"classname"\s+"func_elevator"/.test(block) && /apartment_elevator/.test(block)) out.push(block);
  idx = e + 1;
}
writeFileSync("tool/prefabs/elevator_diescraper_cabin.txt", out.join("\n"), "utf8");
console.log("blocks", out.length, out.join("\n").length);
