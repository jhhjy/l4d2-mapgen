import { VmfDoc } from "./lib/vmf.mjs";
import { writeFileSync } from "node:fs";
const doc = new VmfDoc({ skyname: "sky_l4d_c4m4_hdr", mapName: "particle_test" });
const sky = { top: "Tools/toolsskybox", side: "Tools/toolsskybox", bottom: "Tools/toolsskybox" };
doc.box(-2048, -2048, -64, 2048, 2048, 0, { top: "concrete/blacktop_ext_01", side: "concrete/blacktop_ext_01", bottom: "TOOLS/TOOLSNODRAW" });
doc.box(-2048, -2048, 0, -2016, 2048, 2048, sky);
doc.box(2016, -2048, 0, 2048, 2048, 2048, sky);
doc.box(-2048, -2048, 0, 2048, -2016, 2048, sky);
doc.box(-2048, 2016, 0, 2048, 2048, 2048, sky);
// 多个粒子雨系统，start_active=1
let n = 0;
for (const [x, y] of [[-1024, -1024], [1024, -1024], [-1024, 1024], [1024, 1024], [0, 0]]) {
  doc.entity("info_particle_system", { targetname: `rain_p_${n}`, effect_name: "rain_stream_04", start_active: "1", origin: `${x} ${y} 1200`, angles: "0 0 0", cpoint1_parent: "0", cpoint2_parent: "0", cpoint3_parent: "0", cpoint4_parent: "0", cpoint5_parent: "0", cpoint6_parent: "0", cpoint7_parent: "0" });
  n++;
}
doc.entity("info_player_start", { origin: "0 0 32", angles: "0 90 0" });
doc.entity("light_environment", { origin: "0 0 1800", angles: "0 0 0", pitch: "-38", _light: "255 240 220 300", _ambient: "80 90 110 120", _lightHDR: "-1 -1 -1 1", _lightscaleHDR: "1" });
doc.entity("env_fog_controller", { origin: "0 0 0", fogcolor: "70 78 90", fogcolor2: "70 78 90", fogdir: "1 0 0", fogstart: "200", fogend: "4000", fogenable: "1" });
writeFileSync("maps/particle_test.vmf", doc.toString(), "utf8");
console.log("particle test vmf ok");
