// tool/dispdbg/vmf-points.mjs —— 从 VMF 里读某类实体的 origin，看高度分布
// 用法: node tool/dispdbg/vmf-points.mjs <x.vmf> <classname>
import fs from "node:fs";

const [file, cls] = process.argv.slice(2);
const t = fs.readFileSync(file, "utf8");
const re = /entity\s*\{([\s\S]*?)\n\}/g;
const out = [];
for (const m of t.matchAll(re)) {
  const body = m[1];
  if (!body.includes(`"classname" "${cls}"`)) continue;
  const o = body.match(/"origin"\s+"([-\d.]+) ([-\d.]+) ([-\d.]+)"/);
  if (o) out.push([+o[1], +o[2], +o[3]]);
}
console.log(`${cls}: ${out.length} 个`);
for (const [x, y, z] of out) console.log(`  (${x.toFixed(0)}, ${y.toFixed(0)}, ${z.toFixed(1)})`);
if (out.length > 1) {
  const zs = out.map((p) => p[2]);
  console.log(`  高度差: ${(Math.max(...zs) - Math.min(...zs)).toFixed(1)} units`);
}
