import { VmfDoc } from "./lib/vmf.mjs";
import { writeFileSync } from "node:fs";

const doc = new VmfDoc({ skyname: "sky_l4d_c1_1_hdr", mapName: "elevator_test2" });
const W = "concrete/cinderwall02", F = "concrete/concrete_floor_01", C = "plaster/plaster_ext_20";
const box = (x0, y0, z0, x1, y1, z1, m) => doc.prism([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], z0, z1, { top: m, side: m, bottom: m });

box(-272, -272, -16, 272, 272, 0, F);
box(-272, -272, 256, 272, 272, 272, C);
box(-272, -272, 0, -256, 272, 256, W);
box(256, -272, 0, 272, 272, 256, W);
box(-272, 256, 0, 272, 272, 256, W);
box(-272, -272, 0, 272, -256, 256, W);

// 最小电梯：只做可站立的平台，先验证“能进、能按、能升降”
doc.brushEntity("func_elevator", {
  targetname: "test_elevator", top: "0 0 160", bottom: "0 0 16", speed: "120",
  startsound: "Doors.Move11", stopsound: "Doors.FullOpen4",
}, [-64, -64, 16, 64, 64, 24], "metal/metalwall001a");
doc.entity("info_elevator_floor", { origin: "0 0 16", targetname: "stop1", angles: "0 0 0" });
doc.entity("info_elevator_floor", { origin: "0 0 160", targetname: "stop2", angles: "0 0 0" });
// 平台前方一根小按钮柱，parentname 电梯，跟着平台走
doc.brushEntity("func_button", { targetname: "test_btn1", parentname: "test_elevator", wait: "-1", speed: "5", lip: "0" }, [-8, -80, 48, 8, -72, 64], "metal/metalwall001a", [["OnPressed", "test_elevator", "MoveToFloor", "stop1", "0", "-1"]]);
doc.brushEntity("func_button", { targetname: "test_btn2", parentname: "test_elevator", wait: "-1", speed: "5", lip: "0" }, [-8, -80, 80, 8, -72, 96], "metal/metalwall001a", [["OnPressed", "test_elevator", "MoveToFloor", "stop2", "0", "-1"]]);
doc.entity("info_player_start", { origin: "0 -180 48", angles: "0 90 0" });
doc.entity("info_survivor_position", { origin: "0 -180 48", angles: "0 90 0" });
doc.entity("light", { origin: "0 0 220", _light: "255 240 210 260", _distance: "640", _quadratic: "1" });
doc.entity("env_cubemap", { origin: "0 0 96" });
doc.entity("info_director", { targetname: "director", origin: "0 0 64" });

writeFileSync("maps/elevator_test2.vmf", doc.toString(), "utf8");
console.log("solids", doc.solids.length, "entities", doc.entities.length);


