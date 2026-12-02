// 实验：逐层构造 VMF，定位「no visible sides / vbsp 崩溃」的原因
import { writeFileSync } from "node:fs";
import { VmfDoc } from "./lib/vmf.mjs";

const mats = { top: "concrete/concrete_floor_02b", side: "concrete/concrete_floor_02b", bottom: "TOOLS/TOOLSNODRAW" };
const wallMats = { top: "dev/dev_measurewall01a", side: "dev/dev_measurewall01a", bottom: "dev/dev_measurewall01a" };

function save(name, build) {
  const d = new VmfDoc({ skyname: "sky_l4d_c1_1" });
  build(d);
  d.entity("info_player_start", { origin: "0 0 32" });
  writeFileSync(`maps/_exp_${name}.vmf`, d.toString(), "utf8");
  console.log(`写出 maps/_exp_${name}.vmf`);
}

// A：只有一个盒子（地面）
save("a_box", (d) => {
  d.box(-512, -512, -64, 512, 512, 0, mats);
});

// B：地面 + 一面墙
save("b_1wall", (d) => {
  d.box(-512, -512, -64, 512, 512, 0, mats);
  d.box(-544, -512, 0, 512, -480, 512, wallMats);
});

// C：地面 + 四面墙
save("c_4wall", (d) => {
  d.box(-512, -512, -64, 512, 512, 0, mats);
  d.box(-544, -544, 0, 544, -512, 512, wallMats);
  d.box(-544, 512, 0, 544, 544, 512, wallMats);
  d.box(-544, -512, 0, -512, 512, 512, wallMats);
  d.box(512, -512, 0, 544, 512, 512, wallMats);
});

// D：地面 + 四面墙 + 一个建筑体块
save("d_building", (d) => {
  d.box(-512, -512, -64, 512, 512, 0, mats);
  d.box(-544, -544, 0, 544, -512, 512, wallMats);
  d.box(-544, 512, 0, 544, 544, 512, wallMats);
  d.box(-544, -512, 0, -512, 512, 512, wallMats);
  d.box(512, -512, 0, 544, 512, 512, wallMats);
  d.prism([[-300, -300], [300, -300], [300, 300], [-300, 300]], 0, 400, { top: "plaster/plaster_ext_02", side: "plaster/plaster_ext_02", bottom: "TOOLS/TOOLSNODRAW" });
});
