import { writeFileSync, mkdirSync } from "node:fs";
import { VmfDoc } from "./lib/vmf.mjs";
import { ensureCloudMaterials, addCloudLayers } from "./lib/clouds.mjs";

const name = "cloud_test";
const doc = new VmfDoc({ skyname: "sky_l4d_c1_1_hdr" });
const sky = { top: "Tools/toolsskybox", side: "Tools/toolsskybox", bottom: "Tools/toolsskybox" };
const wall = { top: "coord2map/facade_concrete", side: "coord2map/facade_concrete", bottom: "TOOLS/TOOLSNODRAW" };
const floor = { top: "concrete/blend_sidewalk_01", side: "concrete/blend_sidewalk_01", bottom: "TOOLS/TOOLSNODRAW" };
const gx0 = -768, gy0 = -768, gx1 = 768, gy1 = 768, topZ = 0, skyTop = 260;
doc.box(gx0, gy0, -16, gx1, gy1, 0, floor);
doc.box(gx0 - 16, gy0 - 16, 0, gx1 + 16, gy0, 64, wall);
doc.box(gx0 - 16, gy1, 0, gx1 + 16, gy1 + 16, 64, wall);
doc.box(gx0 - 16, gy0, 0, gx0, gy1, 64, wall);
doc.box(gx1, gy0, 0, gx1 + 16, gy1, 64, wall);
doc.box(gx0 - 32, gy0 - 32, skyTop, gx1 + 32, gy1 + 32, skyTop + 32, sky);
ensureCloudMaterials(mkdirSync("maps/_stage_cloud_test/materials/coord2map", { recursive: true }) || "maps/_stage_cloud_test/materials/coord2map");
addCloudLayers(doc, { gx0, gy0, gx1, gy1, topZ, skyTop });
doc.entity("light_environment", { origin: "0 0 600", angles: "-70 0 0", _light: "255 245 220 200", _ambient: "120 130 160 80", _lightHDR: "-1 -1 -1 1", _ambientHDR: "-1 -1 -1 1", pitch: "-70" });
doc.entity("info_player_start", { origin: "0 0 16", angles: "0 90 35" });
doc.entity("light", { origin: "0 0 200", _light: "255 240 210 300", _distance: "900", _lightHDR: "-1 -1 -1 1" });
writeFileSync(`maps/${name}.vmf`, doc.toString(), "utf8");
console.log("wrote cloud test");



