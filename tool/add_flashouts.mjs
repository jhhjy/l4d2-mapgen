import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/lib/storm3d.mjs";
let s = readFileSync(p, "utf8");
const repl = [
  ['["OnTimer", "storm_flash_far", "TurnOn", "", "0", "-1"],', '["OnTimer", "storm_flash_far", "TurnOn", "", "0", "-1"],\n    ["OnTimer", "storm_fade", "Fade", "", "0.05", "-1"],'],
  ['["OnTimer", "storm_flash_mid", "TurnOn", "", "0.30", "-1"],', '["OnTimer", "storm_flash_mid", "TurnOn", "", "0.30", "-1"],\n    ["OnTimer", "storm_fade", "Fade", "", "0.35", "-1"],'],
  ['["OnTimer", "storm_flash_near", "TurnOn", "", "0.65", "-1"],', '["OnTimer", "storm_flash_near", "TurnOn", "", "0.65", "-1"],\n    ["OnTimer", "storm_fade", "Fade", "", "0.70", "-1"],'],
];
for (const [a, b] of repl) s = s.replace(a, b);
writeFileSync(p, s, "utf8");
console.log("fade outputs added");
