// r440_scale_probe.mjs —— 用工程自有 VmfDoc 生成 scale 键探针图
//
// 为什么改用 VmfDoc：手写 brush 平面点序极易把笔刷写成内外翻转，
// vbsp 会报 "bounds out of range" 并泄漏。VmfDoc 的 side() 已经把
// 「plane 三点 = (p1,p3,p2)」这条实测约定封在里面（见 vmf.mjs:71-79），
// 直接复用可保证一次编译通过。
//
// 输出：D:\L4D2_Work\R440_probe\r440_scale_probe.vmf
// 结构：一个封闭房间 + 4 个 prop_static（背面一排）+ 3 个 prop_dynamic（前排）
//      每个模型只差一个缩放键，用于一张截图判定键是否生效。

import { writeFileSync, mkdirSync } from "node:fs";
import { VmfDoc } from "./lib/vmf.mjs";

const OUT_DIR = "D:/L4D2_Work/R440_probe";
mkdirSync(OUT_DIR, { recursive: true });

// 【A/B 用法】
//   默认：带 uniformscale / modelscale 键，输出 r440_scale_probe.vmf
//   --strip：几何与实体完全一致，只把三个缩放键删掉，输出 r440_scale_nokeys.vmf
// 两张图同机位各拍一张，逐目标比对投影高度，即可判定键是否改变渲染。
const STRIP = process.argv.includes("--strip");
const MAP_NAME = STRIP ? "r440_scale_nokeys" : "r440_scale_probe";

// 房间内壁尺寸（Hammer unit），墙体向外长 16u
const X0 = -320, X1 = 560;
const Y0 = -300, Y1 = 300;
const Z0 = 0, Z1 = 320;
const T = 16;

// 材质取现役 metro c1 里出现最多的 stock 材质
const MAT_FLOOR = "concrete/concrete_floor_01";
const MAT_WALL = "concrete/cinderwall02";
const MAT_CEIL = "metal/ceiling_white01";

// 静态用自动售货机（高约 72u，3 倍放大肉眼可辨），动态用长椅
const MDL_STATIC = "models/props_office/vending_machine01.mdl";
const MDL_DYNAMIC = "models/props_urban/bench001.mdl";

const doc = new VmfDoc({ skyname: "sky_l4d_rural02_ldr" });

// ---------------- 房间六面 ----------------
doc.box(X0 - T, Y0 - T, Z0 - T, X1 + T, Y1 + T, Z0, { top: MAT_FLOOR, side: MAT_WALL, bottom: MAT_WALL });
doc.box(X0 - T, Y0 - T, Z1, X1 + T, Y1 + T, Z1 + T, { top: MAT_CEIL, side: MAT_WALL, bottom: MAT_CEIL });
doc.box(X0 - T, Y0 - T, Z0, X0, Y1 + T, Z1, { top: MAT_WALL, side: MAT_WALL, bottom: MAT_WALL });
doc.box(X1, Y0 - T, Z0, X1 + T, Y1 + T, Z1, { top: MAT_WALL, side: MAT_WALL, bottom: MAT_WALL });
doc.box(X0, Y0 - T, Z0, X1, Y0, Z1, { top: MAT_WALL, side: MAT_WALL, bottom: MAT_WALL });
doc.box(X0, Y1, Z0, X1, Y1 + T, Z1, { top: MAT_WALL, side: MAT_WALL, bottom: MAT_WALL });

// ---------------- 静态对照组（x=140，四个）----------------
// 顺序固定：无键 / uniformscale 3 / modelscale 3 / uniformscale 0.35
const staticY = [-180, -60, 60, 180];
// 键只在默认版本里写；--strip 版本完全不写，作为同机位对照
const SK = STRIP ? {} : { uniformscale: "3" };
doc.entity("prop_static", { targetname: "p_static_none", model: MDL_STATIC, origin: `140 ${staticY[0]} 0` });
doc.entity("prop_static", { targetname: "p_static_uniform3", model: MDL_STATIC, origin: `140 ${staticY[1]} 0`, ...SK });
doc.entity("prop_static", { targetname: "p_static_model3", model: MDL_STATIC, origin: `140 ${staticY[2]} 0`, ...(STRIP ? {} : { modelscale: "3" }) });
doc.entity("prop_static", { targetname: "p_static_uniform03", model: MDL_STATIC, origin: `140 ${staticY[3]} 0`, ...(STRIP ? {} : { uniformscale: "0.35" }) });

// ---------------- 动态对照组（x=380，三个）----------------
const dynY = [-120, 0, 120];
doc.entity("prop_dynamic", { targetname: "p_dyn_none", model: MDL_DYNAMIC, origin: `380 ${dynY[0]} 0`, solid: "6" });
doc.entity("prop_dynamic", { targetname: "p_dyn_model3", model: MDL_DYNAMIC, origin: `380 ${dynY[1]} 0`, solid: "6", ...(STRIP ? {} : { modelscale: "3" }) });
doc.entity("prop_dynamic", { targetname: "p_dyn_uniform3", model: MDL_DYNAMIC, origin: `380 ${dynY[2]} 0`, solid: "6", ...(STRIP ? {} : { uniformscale: "3" }) });

// ---------------- 出生点、灯光、探针脚本 ----------------
doc.entity("info_player_start", { origin: `-260 0 32`, angles: "0 0 0" });
doc.entity("light", { origin: "0 0 300", _light: "255 255 255 320", _distance: "1200", _quadratic: "1" });
doc.entity("light", { origin: "220 -160 260", _light: "190 210 255 200", _distance: "900", _quadratic: "1" });
doc.entity("light", { origin: "220 160 260", _light: "255 235 205 200", _distance: "900", _quadratic: "1" });
// 运行时读 m_flModelScale 的脚本挂载点（脚本已放游戏 scripts/vscripts）
doc.entity("logic_script", { targetname: "r440_script", vscripts: "r440_scale_probe", origin: "0 0 64" });

const out = `${OUT_DIR}/${MAP_NAME}.vmf`;
writeFileSync(out, doc.toString(), "utf8");
console.log("wrote", out, STRIP ? "(无缩放键)" : "(带缩放键)");
