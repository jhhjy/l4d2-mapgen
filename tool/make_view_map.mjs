import { readFileSync, writeFileSync } from "node:fs";
const x = process.argv[2] ?? "0", y = process.argv[3] ?? "0", z = process.argv[4] ?? "700";
let s = readFileSync("maps/chengdu_final.vmf", "utf8");
s = s.replace(/entity\s*\{[^{}]*navcmd[^{}]*\}/g, "");
s = s.replace(/entity\s*\{[^{}]*navauto[^{}]*\}/g, "");
s = s.replace(/(entity\s*\{[^{}]*"classname"\s+"info_player_start"[^{}]*"origin"\s+")([^"]+)(")/, (m, a, b, c) => a + `${x} ${y} ${z}` + c);
writeFileSync("maps/chengdu_view.vmf", s, "utf8");
console.log("view at", x, y, z);
