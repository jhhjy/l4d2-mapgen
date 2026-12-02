import { VmfDoc } from "./lib/vmf.mjs";
import { writeFileSync, copyFileSync } from "node:fs";
const doc = new VmfDoc({ skyname: "sky_l4d_c4m4_hdr", mapName: "rain_min_test" });
const sky = { top: "Tools/toolsskybox", side: "Tools/toolsskybox", bottom: "Tools/toolsskybox" };
// 地面
doc.box(-2048, -2048, -64, 2048, 2048, 0, { top: "concrete/blacktop_ext_01", side: "concrete/blacktop_ext_01", bottom: "TOOLS/TOOLSNODRAW" });
// 四周天空盒墙
doc.box(-2048, -2048, 0, -2016, 2048, 2048, sky);
doc.box(2016, -2048, 0, 2048, 2048, 2048, sky);
doc.box(-2048, -2048, 0, 2048, -2016, 2048, sky);
doc.box(-2048, 2016, 0, 2048, 2048, 2048, sky);
// 雨体积：包住玩家
doc.brushEntity("func_precipitation", { targetname: "rain", origin: "0 0 0", preciptype: "6", rendercolor: "47 47 47", renderamt: "100", minSpeed: "25", maxSpeed: "35" }, [-1024, -1024, 48, 1024, 1024, 2048], "TOOLS/TOOLSTRIGGER");
doc.entity("env_screenoverlay", { targetname: "rain_screen", OverlayName1: "coord2map/rain_overlay", OverlayTime1: "3600", OverlayName2: "coord2map/rain_overlay", OverlayTime2: "3600" });
doc.entity("logic_auto", {}, [["OnMapSpawn", "rain_screen", "StartOverlays", "", "0", "-1"]]);
doc.entity("info_player_start", { origin: "0 0 32", angles: "0 90 0" });
doc.entity("light_environment", { origin: "0 0 1500", angles: "0 0 0", pitch: "-38", _light: "255 240 220 300", _ambient: "80 90 110 120", _lightHDR: "-1 -1 -1 1", _lightscaleHDR: "1" });
doc.entity("env_fog_controller", { origin: "0 0 0", fogcolor: "70 78 90", fogcolor2: "70 78 90", fogdir: "1 0 0", fogstart: "200", fogend: "4000", fogenable: "1" });
doc.entity("ambient_generic", { origin: "0 0 200", message: "ambient/ambience/rainscapes/crucial_waterrain_hard_loop.wav", health: "10", radius: "4000", pitch: "100", spawnflags: "0" });
writeFileSync("maps/rain_min_test.vmf", doc.toString(), "utf8");
console.log("vmf ok");



