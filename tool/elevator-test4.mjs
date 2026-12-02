import { VmfDoc } from "./lib/vmf.mjs";
import { writeFileSync } from "node:fs";
const doc = new VmfDoc({ skyname: "sky_l4d_c1_1_hdr", mapName: "elevator_test3" });
const W = "concrete/cinderwall02", F = "concrete/concrete_floor_01", C = "plaster/plaster_ext_20";
const box = (x0, y0, z0, x1, y1, z1, m) => doc.prism([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], z0, z1, { top: m, side: m, bottom: m });
box(-272, -272, -16, 272, 272, 0, F);
box(-272, -272, 256, 272, 272, 272, C);
box(-272, -272, 0, -256, 272, 256, W);
box(256, -272, 0, 272, 272, 256, W);
box(-272, 256, 0, 272, 272, 256, W);
box(-272, -272, 0, 272, -256, 256, W);

doc.brushEntity("func_elevator", {
  targetname: "elevator_1", top: "0 0 160", bottom: "0 0 16",
  speed: "33", acceleration: "33",
}, [-64, -64, 16, 64, 64, 32], "metal/metalwall001a");
// trigger_push：开始禁用、parent 电梯、按钮 Enable、到楼层 Disable
doc.brushEntity("trigger_push", { targetname: "lift_push", parentname: "elevator_1", pushdir: "0 0 1", speed: "700", spawnflags: "1" }, [-64, -64, 32, 64, 64, 152], "TOOLS/TOOLSNODRAW");
doc.entity("info_elevator_floor", { targetname: "elevator_1_bottom", origin: "0 0 0", angles: "0 0 0" });
doc.entity("info_elevator_floor", { targetname: "elevator_1_top", origin: "0 0 176", angles: "0 0 0" });
doc.brushEntity("func_button", { targetname: "button_1", parentname: "elevator_1", wait: "-1", speed: "5", lip: "0" }, [-28, -74, 84, -4, -64, 108], "models/props_buildables/buildable_button_red", [["OnPressed", "control_top", "Trigger", "", "0", "-1"]]);
doc.brushEntity("func_button", { targetname: "button_2", parentname: "elevator_1", wait: "-1", speed: "5", lip: "0" }, [-28, -74, 40, -4, -64, 64], "models/props_buildables/buildable_button_red", [["OnPressed", "control_bottom", "Trigger", "", "0", "-1"]]);
doc.entity("logic_relay", { targetname: "control_top" }, [["OnTrigger", "elevator_1", "MoveToFloor", "elevator_1_top", "0", "-1"], ["OnTrigger", "lift_push", "Disable", "", "0", "-1"]]);
doc.entity("logic_relay", { targetname: "control_bottom" }, [["OnTrigger", "elevator_1", "MoveToFloor", "elevator_1_bottom", "0", "-1"], ["OnTrigger", "lift_push", "Disable", "", "0", "-1"]]);
doc.entity("info_player_start", { origin: "0 -180 48", angles: "0 90 0" });
doc.entity("info_survivor_position", { origin: "0 -180 48", angles: "0 90 0" });
doc.entity("light", { origin: "0 0 220", _light: "255 240 210 260", _distance: "640", _quadratic: "1" });
doc.entity("info_director", { targetname: "director", origin: "0 0 64" });
writeFileSync("maps/elevator_test3.vmf", doc.toString(), "utf8");
console.log("ok");


