import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const before = s;
s = s.replace(
  'targetname: `${_en}_btn_top`, parentname: _en, wait: "1", speed: "5", lip: "0"',
  'targetname: `${_en}_btn_top`, wait: "1", speed: "5", lip: "0", spawnflags: "1024"'
);
s = s.replace(
  'targetname: `${_en}_btn_bottom`, parentname: _en, wait: "1", speed: "5", lip: "0"',
  'targetname: `${_en}_btn_bottom`, wait: "1", speed: "5", lip: "0", spawnflags: "1024"'
);
if (s === before) throw new Error("no replacement");
writeFileSync(p, s, "utf8");
console.log("patched fixed buttons");
