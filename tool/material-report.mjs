// temp: material coverage report
import { readFileSync, writeFileSync } from "node:fs";
import { MATERIAL_POOLS, MATERIAL_WHITELIST } from "./lib/material-pools.mjs";
const vmf = process.argv[2] || "maps/pooltest.vmf";
const out = process.argv[3] || "maps/pooltest-materials.json";
const t = readFileSync(vmf, "utf8");
const used = new Set([...t.matchAll(/"model"\s+"([^"]+)"/g)].map((m) => m[1]));
const wl = new Set(MATERIAL_WHITELIST);
const cats = {};
for (const [cat, pool] of Object.entries(MATERIAL_POOLS)) {
  const hit = pool.filter((p) => used.has(p));
  cats[cat] = { total: pool.length, used: hit.length, models: hit.map((p) => p.split("/").pop().replace(".mdl", "")) };
}
const uniq = [...wl].filter((p) => used.has(p));
const rep = {
  map: vmf,
  usedModels: uniq.length,
  whitelistModels: wl.size,
  coveragePct: Math.round((uniq.length / wl.size) * 1000) / 10,
  byCategory: cats,
  unused: [...wl].filter((p) => !used.has(p)).map((p) => p.split("/").pop().replace(".mdl", "")),
};
writeFileSync(out, JSON.stringify(rep, null, 1));
console.log(`used/whitelist = ${uniq.length}/${wl.size} (${rep.coveragePct}%)`);
for (const [k, v] of Object.entries(cats)) console.log(`${k}: ${v.used}/${v.total}  [${v.models.join(", ")}]`);
console.log("unused:", rep.unused.join(", "));
