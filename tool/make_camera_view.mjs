import { readFileSync, writeFileSync } from "node:fs";
const [x = "0", y = "0", z = "300", pitch = "0", yaw = "0"] = process.argv.slice(2);
let s = readFileSync("maps/chengdu_final.vmf", "utf8");
s = s.replace(/entity\s*\{[^{}]*navcmd[^{}]*\}/g, "");
s = s.replace(/entity\s*\{[^{}]*navauto[^{}]*\}/g, "");
const add = `entity
{
	"classname" "point_viewcontrol"
	"targetname" "viewcam"
	"origin" "${x} ${y} ${z}"
	"angles" "${pitch} ${yaw} 0"
	"wait" "0"
	"spawnflags" "8"
}
entity
{
	"classname" "logic_auto"
	"targetname" "viewauto"
	connections
	{
		"OnMapSpawn" "viewcam Enable 0 -1"
	}
}
`;
s = s.replace("cameras\n{", add + "cameras\n{");
writeFileSync("maps/chengdu_cam.vmf", s, "utf8");
console.log("camera at", x, y, z, pitch, yaw);


