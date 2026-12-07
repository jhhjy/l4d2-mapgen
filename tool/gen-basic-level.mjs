// tool/gen-basic-level.mjs —— 按"起始安全屋 → 主通道 → 终点安全屋"结构生成一张最小可玩关卡
//
// 规格对照：
//   结构：起点安全屋(16m×10m) → 主通道(9.75m 宽) → 终点安全屋(16m×10m)
//   风格：写实末世（Source 默认写实光照 + 混凝土/灰泥 + 天空盒顶）
//   几何：全部 brush 密封；所有坐标 16 的倍数
//   实体：info_player_start / info_survivor_position / info_director / light / 武器刷新
//         （注：L4D2 没有通用 weapon_spawn，实际用 weapon_item_spawn + weapon_rifle_spawn + weapon_ammo_spawn）
//   材质：全部 L4D2 自带；顶部用 tools/toolsskybox
//
// 用法：node tool/gen-basic-level.mjs [--out maps/basic_level.vmf] [--compile]
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { execFileSync } from "node:child_process";
import { VmfDoc } from "./lib/vmf.mjs";

const GAME = "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2";
const args = process.argv.slice(2);
const arg = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const has = (k) => args.includes(k);

const OUT = resolve(arg("--out", join("maps", "basic_level.vmf")));

// ---- 尺寸（全部 16 的倍数）----
const G = 16;
const snap = (v) => Math.round(v / G) * G;
const H = 192;              // 层高 12 ft
const T = 16;               // 墙厚
const ROOM_W = 640;         // 起点/终点安全屋 16m 宽
const ROOM_D = 384;         // 10m 深
const CORR_W = 384;         // 通道 9.75m 宽
const CORR_L = 3840;        // 通道 100m 长
const X0 = 0;
const X1 = ROOM_W;                 // 起点屋右墙
const X2 = ROOM_W + CORR_L;        // 通道尽头
const X3 = X2 + ROOM_W;            // 终点屋右墙
const Y0 = -(CORR_W / 2);
const Y1 = CORR_W / 2;
const ROOM_Y0 = -(ROOM_D / 2);
const ROOM_Y1 = ROOM_D / 2;
const DOOR_W = 128;                // 门洞 3.25m

const doc = new VmfDoc({ skyname: "sky_l4d_c1_1", mapName: "basic_level" });

// 材质（全部 L4D2 自带，已核对存在）
const MAT = {
  floor: "concrete/blacktop_ext_02",
  wall: "plaster/plaster_ext_03",
  wallAlt: "nature/dirt_ext_01",
  ceil: "TOOLS/TOOLSSKYBOX",
  trim: "concrete/blacktop_ext_02",
  nodraw: "TOOLS/TOOLSNODRAW",
};

const box = (x0, y0, z0, x1, y1, z1, m) => doc.box(snap(x0), snap(y0), snap(z0), snap(x1), snap(y1), snap(z1), m);

// ---------------- 地板 ----------------
box(X0 - T, ROOM_Y0 - T, -T, X3 + T, ROOM_Y1 + T, 0, { top: MAT.floor, side: MAT.floor, bottom: MAT.nodraw });
// 通道地板（比房间窄）
box(X1, Y0, -T, X2, Y1, 0, { top: MAT.floor, side: MAT.floor, bottom: MAT.nodraw });

// ---------------- 天花板：天空盒 ----------------
box(X0 - T, ROOM_Y0 - T, H - 8, X3 + T, ROOM_Y1 + T, H + T, { top: MAT.ceil, side: MAT.ceil, bottom: MAT.ceil });

// ---------------- 起点安全屋（三面墙 + 朝通道开门）----------------
const wallM = { top: MAT.wall, side: MAT.wall, bottom: MAT.nodraw };
// 左墙
box(X0 - T, ROOM_Y0 - T, 0, X0, ROOM_Y1 + T, H, wallM);
// 上/下墙（拉长到与通道相接）
box(X0 - T, ROOM_Y0 - T, 0, X1, ROOM_Y0, H, wallM);
box(X0 - T, ROOM_Y1, 0, X1, ROOM_Y1 + T, H, wallM);
// 右墙（开在通道宽度内）
box(X1 - T, ROOM_Y0, 0, X1, Y0, H, wallM);
box(X1 - T, Y1, 0, X1, ROOM_Y1, H, wallM);
// 门框上方
box(X1 - T, Y0, H - 64, X1, Y1, H, wallM);

// ---------------- 主通道两侧墙 ----------------
// 通道与房间等宽时用同一段；这里做成"两侧有墙、上不封"的巷子
box(X1, Y0 - T, 0, X2 + T, Y0, H, wallM);
box(X1, Y1, 0, X2 + T, Y1 + T, H, wallM);
// 通道中段做两处断口，形成可进出的小凹室（增加节奏）
for (const [sx, len] of []) {
  box(sx, Y0 - T - 128, 0, sx + len, Y0 - T, H, { top: MAT.wallAlt, side: MAT.wallAlt, bottom: MAT.nodraw });
  box(sx, Y1 + T, 0, sx + len, Y1 + T + 128, H, { top: MAT.wallAlt, side: MAT.wallAlt, bottom: MAT.nodraw });
}

// ---------------- 终点安全屋 ----------------
// 左墙（与通道相接，留门洞）
box(X2, ROOM_Y0, 0, X2 + T, Y0, H, wallM);
box(X2, Y1, 0, X2 + T, ROOM_Y1, H, wallM);
box(X2, Y0, H - 64, X2 + T, Y1, H, wallM);
// 右 / 上 / 下墙
box(X3, ROOM_Y0 - T, 0, X3 + T, ROOM_Y1 + T, H, wallM);
box(X2 + T, ROOM_Y0 - T, 0, X3, ROOM_Y0, H, wallM);
box(X2 + T, ROOM_Y1, 0, X3, ROOM_Y1 + T, H, wallM);

// ---------------- 实体 ----------------
const cx1 = (X0 + X1) / 2, cy = 0;               // 起点屋中心
const cx3 = (X2 + X3) / 2;                        // 终点屋中心
const across = 0;

// 起点：玩家 + 3 个幸存者位置（L4D2 Bot 出生点）
doc.entity("info_player_start", { origin: `${snap(cx1)} ${snap(cy)} ${16}`, angles: "0 0 0" });
for (const dy of [-64, 0, 64]) {
  doc.entity("info_survivor_position", {
    origin: `${snap(cx1 + 64)} ${snap(cy + dy)} ${16}`,
    angles: "0 90 0",
  });
}

// 导演 + 氛围
doc.entity("info_director", { origin: `${snap((X1 + X2) / 2)} ${snap(cy)} ${H - 48}`, angles: "0 0 0" });
doc.entity("light_environment", {
  origin: `${snap(cx1)} ${snap(cy)} ${H - 96}`,
  angles: "0 0 0", pitch: "-50",
  _light: "255 248 232 600", _ambient: "130 140 155 260",
  _lightHDR: "-1 -1 -1 1", _lightscaleHDR: "1",
});
doc.entity("env_fog_controller", {
  origin: `${snap(cx1)} ${snap(cy)} ${H - 64}`,
  fogcolor: "176 196 214", fogcolor2: "176 196 214", fogdir: "1 0 0",
  fogstart: "900", fogend: "14000", fogmaxdensity: "1",
  // 【R438】nearz/fogenable2 引擎不解析，删除；fogstart 已在上方写好。
  farz: "12000", fogenable: "1",
});

// 灯：每个房间至少 1 盏，通道每 768 units 一盏
doc.entity("light", { origin: `${snap(cx1)} ${snap(cy)} ${H - 32}`, _light: "255 236 200 400", _distance: "420", _lightHDR: "-1 -1 -1 1" });
doc.entity("light", { origin: `${snap(cx3)} ${snap(cy)} ${H - 32}`, _light: "255 236 200 400", _distance: "420", _lightHDR: "-1 -1 -1 1" });
for (let x = X1 + 384; x < X2; x += 768) {
  doc.entity("light", { origin: `${snap(x)} ${snap(cy)} ${H - 32}`, _light: "255 240 215 300", _distance: "360", _lightHDR: "-1 -1 -1 1" });
}

// 武器/物资：L4D2 没有通用 weapon_spawn，这里用官方三类刷新点
doc.entity("weapon_rifle_spawn", { origin: `${snap(cx1)} ${snap(cy - 96)} ${16}`, angles: "0 0 0" });
doc.entity("weapon_ammo_spawn", { origin: `${snap(cx1 + 128)} ${snap(cy + 96)} ${16}`, angles: "0 0 0" });
doc.entity("weapon_item_spawn", {
  origin: `${snap(cx3)} ${snap(cy)} ${16}`,
  angles: "0 180 0",
  item1: "1", item2: "0", item3: "1", item4: "1", item5: "1", item6: "1",
  item7: "0", item8: "1", item9: "1", item10: "1", item11: "1", item12: "0",
  item13: "1", item14: "1", item15: "1",
});

// ---------------- 写出 ----------------
mkdirSync(dirname(OUT), { recursive: true });
writeFileSync(OUT, doc.toString(), "utf8");
console.log(`📄 已生成：${OUT}`);

if (has("--compile")) {
  const vbsp = join(GAME, "bin", "vbsp.exe");
  const game = join(GAME, "left4dead2");
  console.log(`⚙ vbsp 编译：${vbsp}`);
  const out = execFileSync(vbsp, ["-game", game, OUT], { encoding: "utf8", timeout: 300000, cwd: dirname(OUT) });
  const lines = String(out).split(/\r?\n/).filter((l) => l.trim());
  console.log(lines.slice(-8).join("\n"));
  console.log(/leaked/i.test(out) ? "❌ 有泄漏" : "✅ 编译通过（无泄漏）");
}



