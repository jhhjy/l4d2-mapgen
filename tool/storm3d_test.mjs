import { VmfDoc } from "./lib/vmf.mjs";
import { writeFileSync, copyFileSync } from "node:fs";
const doc = new VmfDoc({ skyname: "sky_l4d_c4m4_hdr", mapName: "storm3d_test" });
const sky = { top: "Tools/toolsskybox", side: "Tools/toolsskybox", bottom: "Tools/toolsskybox" };
// 地面
doc.box(-4096, -4096, -64, 4096, 4096, 0, { top: "concrete/blacktop_ext_01", side: "concrete/blacktop_ext_01", bottom: "TOOLS/TOOLSNODRAW" });
// 主图天空盒外墙
doc.box(-4096, -4096, 0, -4064, 4096, 4096, sky);
doc.box(4064, -4096, 0, 4096, 4096, 4096, sky);
doc.box(-4096, -4096, 0, 4096, -4064, 4096, sky);
doc.box(-4096, 4064, 0, 4096, 4096, 4096, sky);
doc.box(-4096, -4096, 4096, 4096, 4096, 4128, sky);
// 3D 天空盒：sky_camera 所在的封闭房间
const Z = -15000;
doc.box(-8192, -8192, Z - 4096, 8192, 8192, Z - 4000, sky);
doc.box(-8192, -8192, Z + 4096, 8192, 8192, Z + 4192, sky);
doc.box(-8192, -8192, Z - 4000, -8000, 8192, Z + 4096, sky);
doc.box(8000, -8192, Z - 4000, 8192, 8192, Z + 4096, sky);
doc.box(-8192, -8192, Z - 4000, 8192, -8000, Z + 4096, sky);
doc.box(-8192, 8000, Z - 4000, 8192, 8192, Z + 4096, sky);
doc.entity("sky_camera", { origin: `0 0 ${Z}`, scale: "0.0625", angles: "0 0 0" });
// 官方天气实例
doc.entity("func_instance", { file: "instance/c4m4_storm_logic.vmf", origin: "0 0 0", angles: "0 0 0", fixup_style: "0" });
doc.entity("func_instance", { file: "instance/c4m4_environment_ents.vmf", origin: "0 0 0", angles: "0 0 0", fixup_style: "0" });
doc.entity("func_instance", { file: "instance/c4m4_storm_ents.vmf", origin: `0 0 ${Z}`, angles: "0 0 0", fixup_style: "0" });
// 雨体积
doc.brushEntity("func_precipitation", { targetname: "rain", preciptype: "6", rendercolor: "47 47 47", renderamt: "100", minSpeed: "25", maxSpeed: "35" }, [-4096, -4096, 48, 4096, 4096, 4096], "TOOLS/TOOLSTRIGGER");
// 室内 blocker（示例：出生点小屋）
doc.brushEntity("func_precipitation_blocker", {}, [-512, -512, 0, 512, 512, 512], "TOOLS/TOOLSTRIGGER");
doc.entity("info_player_start", { origin: "0 0 32", angles: "0 90 0" });
doc.entity("light_environment", { origin: "0 0 3600", angles: "0 0 0", pitch: "-38", _light: "255 240 220 300", _ambient: "80 90 110 120", _lightHDR: "-1 -1 -1 1", _lightscaleHDR: "1" });
doc.entity("env_fog_controller", { origin: "0 0 0", fogcolor: "70 78 90", fogcolor2: "70 78 90", fogdir: "1 0 0", fogstart: "200", fogend: "4000", fogenable: "1" });
writeFileSync("maps/storm3d_test.vmf", doc.toString(), "utf8");
console.log("vmf ok");



