import { readFileSync, writeFileSync } from "node:fs";
const p = "maps/chengdu_final.vmf";
let s = readFileSync(p, "utf8");
if (!s.includes("nav_generate")) {
  const add = `entity
{
	"classname" "point_servercommand"
	"targetname" "navcmd"
}
entity
{
	"classname" "logic_auto"
	"targetname" "navauto"
	"OnMapSpawn" "navcmd,Command,sv_cheats 1; nav_generate,,0,-1"
}
`;
  s = s.replace("cameras\n{", add + "cameras\n{");
  writeFileSync(p, s, "utf8");
  console.log("injected");
} else console.log("exists");
