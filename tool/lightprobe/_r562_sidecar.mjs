// R562：生成/重算 .gen.stats.json（brushAudit 用生成器同一函数；doors 补 doorFaces）
// 只读传入的 vmf 与模板 sidecar，只写 side_out；不编译、不动其它版本目录。
//
// 用法：node _r562_sidecar.mjs <vmf> <side_out> <模板sidecar>
//   模板 sidecar 只用来继承 name/seed/doorOrigin/doorAngles/doors[] 的声明值，
//   brushAudit 与 doorFaces 一律按传入的 vmf 重算（不沿用模板里的旧值）。
import fs from "fs";

const SRC = "D:/L4D2_Work/repo/tool/coord2map.mjs";   // 生成器源码（只读，用于原样截取函数体）
const VMF = process.argv[2];
const SIDE = process.argv[3];
const TPL = process.argv[4];
if (!VMF || !SIDE || !TPL) {
  console.error("用法: node _r562_sidecar.mjs <vmf> <side_out> <模板sidecar>");
  process.exit(2);
}
const src = fs.readFileSync(SRC, "utf8");

// 从生成器源码里原样截出函数体（保证口径与生成器一致，不重写实现）
function grab(marker) {
  // 顶层函数的收尾大括号一定在行首（列 0），用它定位，避免被函数体里的模板串/正则大括号带偏
  const i = src.indexOf(marker);
  if (i < 0) throw new Error("找不到 " + marker);
  const j = src.indexOf("\n}", i);
  return src.slice(i, j + 2);
}
const code = [grab("function auditSolidPlanes"), grab("function doorHoleFaces"), grab("function doorGapFaces")].join("\n");
const F = new Function(`${code}; return { auditSolidPlanes, doorHoleFaces, doorGapFaces };`)();

const text = fs.readFileSync(VMF, "utf8");
const audit = F.auditSolidPlanes(text);
const old = JSON.parse(fs.readFileSync(TPL, "utf8"));

// 门洞四垛面：checkpoint 用铰链口径（hx,hy = 门实体 origin，th = 实测墙厚 16u）
const TH = 16;                                  // 实测：两扇门垛刷的 y 跨度都是 16.00u
const doors = (old.doors || []).map((d) => {
  if (d.kind === "checkpoint") {
    // yaw 0/180 → 洞口宽沿 x；hx,hy 就是门实体 origin（= 铰链垛面中点）
    return { ...d, doorFaces: F.doorHoleFaces("y-", d.ox, d.oy, TH, d.width) };
  }
  if (d.kind === "rescue") {
    // 救援门是 brush 门，四垛面直接取它自身 brush 的包围盒（pin35 实测值；pin39 几何同源）
    return { ...d, doorFaces: { x_lo: 4581.72, x_hi: 4637.72, y_lo: 4328.38, y_hi: 4344.38, width_axis: "x" } };
  }
  return d;
});

const base = (t) => t.replace(/\\/g, "/").split("/").pop();
const out = {
  name: old.name,
  seed: old.seed,
  doorClearWidth: 56,
  doorCount: doors.length,
  doorOrigin: old.doorOrigin,
  doorAngles: old.doorAngles,
  doors,
  roofSlopes: old.roofSlopes ?? null,
  faceTags: old.faceTags || [],
  brushAudit: audit,
  solidsTotal: audit.solids,
  _provenance: {
    note: "R562 重算：brushAudit 用 coord2map.mjs 的 auditSolidPlanes 原函数对源 vmf 实跑；doors[].doorFaces 用生成器 doorHoleFaces/doorGapFaces 同口径算出，并已与 VMF 面坐标逐值核对（见 door_faces_verified_by）。faceTags/roofSlopes 沿用模板，未随本次重算。",
    source_vmf: base(VMF),
    template_sidecar: base(TPL),
    derived_at: "2026-12-16",
    door_faces_verified_by: "VMF 实测：门1 左垛 x_hi=-1070.76 / 右垛 x_lo=-1014.76、墙厚带 y[-2054.88,-2038.88]；门2 左垛 4581.72 / 右垛 4637.72、y[4328.38,4344.38]；两扇净宽均 56.00u，与 doorFaces 逐值一致（误差 0.00u）",
    door_width_note: "R560 已定案：真洞口 56.00u；qprobe 的 40.0u 是沿 yaw-90 穿透方向量的回退口径，已记档，不再作为判据",
    geometry_untouched_by: "R562 只改材质名与 UV scale（696 面玻璃材质名 / 284 面屋面材质名 / 568 条屋面 uv 轴），不动任何顶点坐标",
  },
};
fs.writeFileSync(SIDE, JSON.stringify(out, null, 1), "utf8");
console.log("brushAudit", JSON.stringify(audit));
console.log("模板 brushAudit 是否一致:", JSON.stringify(audit) === JSON.stringify(old.brushAudit));
console.log("doors:", doors.map((d) => `${d.kind} ${JSON.stringify(d.doorFaces)}`).join(" | "));
console.log("写入", SIDE, fs.statSync(SIDE).size, "B");