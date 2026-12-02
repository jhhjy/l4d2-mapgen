import { writeFileSync, mkdirSync } from "node:fs";
import { VmfDoc } from "./lib/vmf.mjs";

const variant = process.argv[2] || "2d";
const name = "sky_test_" + variant;
const doc = new VmfDoc({ skyname: "sky_l4d_c1_1" });
const sky = { top: "Tools/toolsskybox", side: "Tools/toolsskybox", bottom: "Tools/toolsskybox" };
const wall = { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" };
const floor = { top: "concrete/blend_sidewalk_01", side: "concrete/blend_sidewalk_01", bottom: "TOOLS/TOOLSNODRAW" };
const H = 256, T = 16, S = 512;
doc.box(-S - T, -S - T, -T, S + T, S + T, 0, floor);          // 地面
// 四面上半段天空 + 下半段墙
doc.box(-S - T, -S - T, 0, S + T, -S, H, wall);               // y-
doc.box(-S - T, S, 0, S + T, S + T, H, wall);                 // y+
doc.box(-S - T, -S, 0, -S, S, H, wall);                       // x-
doc.box(S, -S, 0, S + T, S, H, wall);                         // x+
doc.box(-S - T, -S - T, H, S + T, S + T, H + T, sky);         // 顶盖
// 顶部四周一圈天空缝（让抬头/平视都能看到天空）
doc.box(-S - T, -S - T, H - 64, S + T, -S, H, sky);
doc.box(-S - T, S, H - 64, S + T, S + T, H, sky);
doc.box(-S - T, -S, H - 64, -S, S, H, sky);
doc.box(S, -S, H - 64, S + T, S, H, sky);
doc.entity("light_environment", {
  origin: "0 0 240", angles: "-45 30 0", _light: "255 245 220 200", _ambient: "120 130 160 80",
  _lightHDR: "-1 -1 -1 1", _ambientHDR: "-1 -1 -1 1", pitch: "-45",
});
doc.entity("info_player_start", { origin: "0 0 16", angles: "0 90 0" });
doc.entity("light", { origin: "0 0 160", _light: "255 240 210 300", _distance: "600", _lightHDR: "-1 -1 -1 1" });
if (variant === "3d") {
  const ox = 4096, SS = 512, tt = 16;
  const shell = sky;
  doc.box(ox - SS - tt, -SS - tt, -SS - tt, ox + SS + tt, SS + tt, -SS, shell);
  doc.box(ox - SS - tt, -SS - tt, SS, ox + SS + tt, SS + tt, SS + tt, shell);
  doc.box(ox - SS - tt, -SS - tt, -SS, ox + SS + tt, -SS + tt, SS, shell);
  doc.box(ox - SS - tt, SS - tt, -SS, ox + SS + tt, SS + tt, SS, shell);
  doc.box(ox - SS - tt, -SS, -SS, ox - SS, SS, SS, shell);
  doc.box(ox + SS, -SS, -SS, ox + SS + tt, SS, SS, shell);
  doc.entity("sky_camera", { origin: `${ox} 0 0`, scale: "0.0625" });
}
mkdirSync("maps", { recursive: true });
writeFileSync(`maps/${name}.vmf`, doc.toString(), "utf8");
console.log("wrote", `maps/${name}.vmf`);
