// 实验 E/F：验证「封顶」能消除泄漏
import { writeFileSync } from "node:fs";
import { VmfDoc } from "./lib/vmf.mjs";

const ground = { top: "concrete/concrete_floor_02b", side: "concrete/concrete_floor_02b", bottom: "TOOLS/TOOLSNODRAW" };
const wall = { top: "dev/dev_measurewall01a", side: "dev/dev_measurewall01a", bottom: "dev/dev_measurewall01a" };
const sky = { top: "TOOLS/TOOLSSKYBOX", side: "TOOLS/TOOLSSKYBOX", bottom: "TOOLS/TOOLSSKYBOX" };

function save(name, build) {
  const d = new VmfDoc({ skyname: "sky_l4d_c1_1" });
  build(d);
  d.entity("info_player_start", { origin: "0 0 32" });
  d.entity("light_environment", { origin: "0 0 400", angles: "0 0 0", pitch: "-45", _light: "255 248 235 500", _ambient: "120 130 145 180" });
  writeFileSync(`maps/_exp_${name}.vmf`, d.toString(), "utf8");
}

// E：地面 + 四面墙 + 天空天花板
save("e_ceiling", (d) => {
  d.box(-512, -512, -64, 512, 512, 0, ground);
  d.box(-544, -544, 0, 544, -512, 512, wall);
  d.box(-544, 512, 0, 544, 544, 512, wall);
  d.box(-544, -512, 0, -512, 512, 512, wall);
  d.box(512, -512, 0, 544, 512, 512, wall);
  d.box(-544, -544, 512, 544, 544, 544, sky);   // 天花板
});

// F：同上 + 建筑体块
save("f_full", (d) => {
  d.box(-512, -512, -64, 512, 512, 0, ground);
  d.box(-544, -544, 0, 544, -512, 512, wall);
  d.box(-544, 512, 0, 544, 544, 512, wall);
  d.box(-544, -512, 0, -512, 512, 512, wall);
  d.box(512, -512, 0, 544, 512, 512, wall);
  d.box(-544, -544, 512, 544, 544, 544, sky);
  d.prism([[-300, -300], [300, -300], [300, 300], [-300, 300]], 0, 400, { top: "plaster/plaster_ext_03", side: "plaster/plaster_ext_03", bottom: "TOOLS/TOOLSNODRAW" });
});
console.log("已写出 maps/_exp_e_ceiling.vmf / _exp_f_full.vmf");
