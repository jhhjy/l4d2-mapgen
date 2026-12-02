// 临时探针：给 island_probe.vmf 加一个 point_viewcontrol 相机，
// 只为截图验证灯塔/海面，不进入生成器正式产物。
// 关键：point_viewcontrol 的 spawnflags 8 = Infinite Hold Time；wait 不能为 0，
// 同时 logic_auto 用 Enable 的 survivor 参数 !player，否则相机会被立即释放。
import { readFileSync, writeFileSync } from "node:fs";

const src = process.argv[2];
const out = process.argv[3];
let s = readFileSync(src, "utf8");
s = s.replace(/entity\s*\{[^{}]*"targetname"\s+"island_cam"[^{}]*\}/g, "");
s = s.replace(/entity\s*\{[^{}]*"targetname"\s+"island_cam_auto"[^{}]*\}/g, "");
const add = `entity
{
	"classname" "point_viewcontrol"
	"targetname" "island_cam"
	"origin" "242 -2008 300"
	"angles" "-2 90 0"
	"wait" "10"
	"spawnflags" "8"
}
entity
{
	"classname" "logic_auto"
	"targetname" "island_cam_auto"
	connections
	{
		"OnMapSpawn" "island_cam,Enable,!player,3,-1"
	}
}
`;
s = s.replace("cameras\n{", add + "cameras\n{");
writeFileSync(out, s, "utf8");
console.log(`camera patch -> ${out}`);
