import { writeFileSync, mkdirSync } from "node:fs";
import { VmfDoc } from "./lib/vmf.mjs";
const doc = new VmfDoc({ skyname: "sky_l4d_c1_1_hdr" });
const wall = { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" };
const floor = { top: "concrete/blend_sidewalk_01", side: "concrete/blend_sidewalk_01", bottom: "TOOLS/TOOLSNODRAW" };
const sky = { top: "Tools/toolsskybox", side: "Tools/toolsskybox", bottom: "Tools/toolsskybox" };
// 地面
doc.box(-512, -512, -16, 512, 512, 0, floor);
// 后墙带门洞：洞宽112 高176，墙在 y=256
doc.box(-512, 256, 0, -56, 272, 176, wall);
doc.box(56, 256, 0, 512, 272, 176, wall);
doc.box(-56, 256, 176, 56, 272, 256, wall); // 门楣
// 左右墙 + 顶（天空）
doc.box(-528, -512, 0, -512, 272, 256, wall);
doc.box(512, -512, 0, 528, 272, 256, wall);
doc.box(-528, -528, 0, 528, -512, 256, wall);
doc.box(-528, -528, 256, 528, 528, 272, sky);
// 官方安全门模型，居中放在门洞（x=0,y=264,z=0）
doc.prismEntity("func_door", {
  angles: "0 0 0", spawnflags: "1280", speed: "100", distance: "112", wait: "3",
}, [[-56, 256], [56, 256], [56, 272], [-56, 272]], 0, 176, { top: "models/props_doors/doormainmetalwindow01", side: "models/props_doors/doormainmetalwindow01", bottom: "models/props_doors/doormainmetalwindow01" });
doc.entity("light_environment", { origin: "0 0 240", angles: "-30 180 0", _light: "255 245 220 200", _ambient: "140 150 170 100", _lightHDR: "-1 -1 -1 1", _ambientHDR: "-1 -1 -1 1" });
doc.entity("info_player_start", { origin: "0 -128 16", angles: "0 90 0" });
doc.entity("light", { origin: "0 -64 180", _light: "255 240 210 300", _distance: "600", _lightHDR: "-1 -1 -1 1" });
writeFileSync("maps/door_test.vmf", doc.toString(), "utf8");
console.log("door test vmf written");


