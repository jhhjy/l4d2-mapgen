// tool/dispdbg/vmf-solids.mjs —— 检查 VMF 里异常笔刷（面数过多/退化）
// 用法: node tool/dispdbg/vmf-solids.mjs <x.vmf>
import fs from "node:fs";

const file = process.argv[2];
const t = fs.readFileSync(file, "utf8");
const re = /(?:^|\n)(\s*)solid\s*\{/g;
const counts = new Map();
let m;
while ((m = re.exec(t))) {
  const start = m.index + m[0].indexOf("solid");
  let j = t.indexOf("{", start), depth = 0, end = j;
  for (; end < t.length; end++) {
    if (t[end] === "{") depth++;
    else if (t[end] === "}") { depth--; if (!depth) break; }
  }
  const body = t.slice(start, end + 1);
  const sides = (body.match(/(?:^|\n)\s*side\s*\{/g) || []).length;
  counts.set(sides, (counts.get(sides) || 0) + 1);
  if (sides > 8 || sides < 3) {
    console.log(`异常笔刷：${sides} 面，长度 ${body.length}`);
    console.log(body.slice(0, 700).replace(/\n/g, " | "));
    console.log("---");
  }
}
console.log("面数分布:", [...counts.entries()].sort((a, b) => a[0] - b[0]).map(([k, v]) => `${k}面×${v}`).join(", "));
