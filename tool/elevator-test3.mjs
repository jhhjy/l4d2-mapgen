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

doc.brushEntity("func_movelinear", {
  targetname: "lift_platform", movedir: "-90 0 0", speed: "100", movedistance: "144", startposition: "0", blockdamage: "1000",
}, [-64, -64, 16, 64, 64, 24], "metal/metalwall001a");
doc.brushEntity("trigger_push", {
  parentname: "lift_platform", pushdir: "0 0 1", speed: "100", spawnflags: "0",
}, [-64, -64, 24, 64, 64, 96], "TOOLS/TOOLSNODRAW");
doc.entity("info_target", { targetname: "lift_bottom", origin: "0 0 16" });
doc.entity("info_target", { targetname: "lift_top", origin: "0 0 160" });

// 真正的按键：不可见 func_button + 官方按钮面板模型
doc.brushEntity("func_button", { targetname: "lift_up_btn", wait: "1", speed: "5", lip: "0", spawnflags: "0" }, [-52, -96, 84, -28, -88, 108], "models/props_buildables/buildable_button_red", [["OnPressed", "lift_platform", "Open", "", "0", "-1"]]);
doc.brushEntity("func_button", { targetname: "lift_down_btn", wait: "1", speed: "5", lip: "0", spawnflags: "0" }, [-52, -96, 44, -28, -88, 68], "models/props_buildables/buildable_button_red", [["OnPressed", "lift_platform", "Close", "", "0", "-1"]]);
doc.entity("prop_dynamic", { model: "models/props_urban/elevator_buttons001.mdl", parentname: "lift_platform", origin: "0 -72 92", angles: "0 270 0", skin: "0" });
doc.entity("prop_dynamic", { model: "models/props_urban/elevator_buttons001.mdl", parentname: "lift_platform", origin: "0 -72 52", angles: "0 270 0", skin: "0" });
doc.entity("light", { origin: "0 -120 140", _light: "255 240 210 260", _distance: "420", _quadratic: "1" });

doc.entity("info_player_start", { origin: "0 -180 48", angles: "0 90 0" });
doc.entity("info_survivor_position", { origin: "0 -180 48", angles: "0 90 0" });
doc.entity("light", { origin: "0 0 220", _light: "255 240 210 260", _distance: "640", _quadratic: "1" });
doc.entity("env_cubemap", { origin: "0 0 96" });
doc.entity("info_director", { targetname: "director", origin: "0 0 64" });
writeFileSync("maps/elevator_test3.vmf", doc.toString(), "utf8");
console.log("ok");




