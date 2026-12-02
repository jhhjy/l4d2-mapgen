import { readFileSync, writeFileSync } from "node:fs";
let t = readFileSync("maps/xian_8548.vmf", "utf8");
const i = t.indexOf('"classname" "info_player_start"');
const j = t.indexOf('"origin"', i);
const k = t.indexOf("\n", j);
const line = t.slice(j, k).replace(/"origin"\s+"[^"]+"/, '"origin" "-6188 6052 540"');
t = t.slice(0, j) + line + t.slice(k);
writeFileSync("maps/ladder_test.vmf", t);
console.log("ok");
