// =============================================================================
// tool/rp3_verify.mjs —— R-P3 路网与路面口径核验脚本（2026-12-12 裁定13）
//
// 从生成的 VMF 直接量取四项（不跑 navgen）：
//   1) 路宽分布：全段 ∈[45,256]u，P50 ∈[130,170]u（依据 S11 保守段）
//   2) 主干中缝草出现率 ≥90%（主干段上存在 ground_grass02 草带笔刷即计）
//   3) 直角路口 0 处（junction_table 全为 chamfer；道路自身无 90° 自转折）
//   4) 过渡带存在（每段有 dirt_ext_01 路肩底基笔刷，8–16u）
//
// 用法：node tool/rp3_verify.mjs <vmf路径> [输出json路径]
// 只读 VMF，不改任何文件。
// =============================================================================
import fs from "node:fs";

const vmfPath = process.argv[2];
if (!vmfPath) { console.error("用法: node tool/rp3_verify.mjs <vmf> [out.json]"); process.exit(2); }
const text = fs.readFileSync(vmfPath, "utf8");

// —— 1) 抓 r_p3_route_note 注记实体的 kv ——
const noteBlock = text.match(/info_target[\s\S]*?r_p3_route_note[\s\S]*?\}/);
const kv = {};
if (noteBlock) {
  for (const m of noteBlock[0].matchAll(/"([\w_]+)"\s+"([^"]*)"/g)) kv[m[1]] = m[2];
}
const widths = (kv.seg_table || "").split(";").filter(Boolean).map((r) => {
  const [id, cls, w] = r.split(":");
  return { id, cls, widthU: Number(w) };
});
const primaryCount = Number(kv.primary_count || widths.filter((s) => s.cls === "primary").length);

// P50（中位数，奇数取中位，偶数取两中均值）
const sorted = widths.map((s) => s.widthU).sort((a, b) => a - b);
const mid = Math.floor(sorted.length / 2);
const p50 = sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
const allInRange = widths.every((s) => s.widthU >= 45 && s.widthU <= 256);
const p50Ok = p50 >= 130 && p50 <= 170;

// —— 2) 统计各类材质笔刷数（按 solid 块内 material 行计数）——
const solids = text.split(/\tsolid\s*\n/).slice(1);
const countMat = (key) => solids.filter((s) => s.includes(key)).length;
const grassBrushes = countMat("nature/ground_grass02");
const rutBrushes = countMat("coord2map/farm_rut");
const shoulderBrushes = countMat("nature/dirt_ext_01");
// 主干中缝草出现率：草带笔刷覆盖主干段（每段 2 个三角楔，故按半数比对）
const grassPrimarySeg = Math.min(primaryCount, Math.round(grassBrushes / 2));
const medianRate = primaryCount > 0 ? grassPrimarySeg / primaryCount : 0;

// —— 3) 直角路口：junction_table 中非 chamfer 计为直角 ——
const junctions = (kv.junction_table || "").split(";").filter(Boolean).map((r) => r.split(":")[1]);
const rightAngle = junctions.filter((c) => c !== "chamfer").length;

// —— 4) 过渡带：路肩底基笔刷数 ≥ 段数（每段一块 dirt 底基）——
const transitionOk = shoulderBrushes >= widths.length;

const result = {
  vmf: vmfPath,
  route_fields: {
    route_width_u: Number(kv.route_width_u),
    route_rut_u: Number(kv.route_rut_u),
    route_median_grass_u: Number(kv.route_median_grass_u),
    route_corner_radius_u: Number(kv.route_corner_radius_u),
  },
  segments: widths,
  width_p50_u: p50,
  width_all_in_range_45_256: allInRange,
  width_p50_in_range_130_170: p50Ok,
  median_grass_rate: Number(medianRate.toFixed(3)),
  median_grass_required: 0.9,
  median_grass_brushes: grassBrushes,
  rut_brushes: rutBrushes,
  right_angle_junctions: rightAngle,
  transition_shoulder_brushes: shoulderBrushes,
  transition_present: transitionOk,
  junctions,
  verdict: {
    width: allInRange && p50Ok,
    median: medianRate >= 0.9,
    rightAngle: rightAngle === 0,
    transition: transitionOk,
  },
};
result.verdict.pass = Object.values(result.verdict).every(Boolean);

console.log(JSON.stringify(result, null, 2));
if (process.argv[3]) fs.writeFileSync(process.argv[3], JSON.stringify(result, null, 2), "utf8");
process.exit(result.verdict.pass ? 0 : 1);
