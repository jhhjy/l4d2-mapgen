import { readFileSync } from "node:fs";
const t = readFileSync("maps/xian_8548.vmf", "utf8");
const e = t.indexOf('"classname" "func_elevator"');
console.log("elevator ctx", t.slice(Math.max(0, e - 400), e + 200).split(/\r?\n/).filter((l) => /origin|targetname|top|bottom/.test(l)));
const s = t.indexOf('"classname" "info_player_start"');
console.log("spawn ctx", t.slice(Math.max(0, s - 200), s + 100).split(/\r?\n/).filter((l) => /origin|classname/.test(l)));
