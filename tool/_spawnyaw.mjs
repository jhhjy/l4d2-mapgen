import { readFileSync } from "node:fs";
const t = readFileSync("maps/xian_8548.vmf", "utf8");
const i = t.indexOf('"classname" "info_player_start"');
console.log(t.slice(i - 300, i + 400));
