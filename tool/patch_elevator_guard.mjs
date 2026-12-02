import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const old = `            {
              const _eid = stats.elevators || 0;`;
const neu = `            if (Math.max(...inner.map(q => q[0])) - Math.min(...inner.map(q => q[0])) >= 512 &&
                Math.max(...inner.map(q => q[1])) - Math.min(...inner.map(q => q[1])) >= 512) {
              const _eid = stats.elevators || 0;`;
if (!s.includes("Math.max(...inner.map")) {
  if (!s.includes(old)) throw new Error("elevator block marker missing");
  s = s.replace(old, neu);
  writeFileSync(p, s, "utf8");
  console.log("guarded elevator by room size");
} else console.log("already guarded");
