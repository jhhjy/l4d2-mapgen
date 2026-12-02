const fs = require("fs");
// 1) 打包脚本：带上当前运行的 node，实现零依赖
let p = "tool/package-app.mjs";
let t = fs.readFileSync(p, "utf8");
if (!t.includes("runtime")) {
  const anchor = '// 4) 启动器（把当前目录当工作区）';
  t = t.replace(anchor, `// 3.5) 随包携带 Node 运行时（零依赖）
try {
  const nodeExe = process.execPath;
  if (nodeExe && fs.existsSync(nodeExe)) {
    mkdirSync(join(OUT, "runtime"), { recursive: true });
    cpSync(nodeExe, join(OUT, "runtime", "node.exe"));
    console.log("已打包 Node 运行时：", nodeExe);
  }
} catch (e) { console.log("⚠ 打包 Node 失败：", e.message); }

${anchor}`);
  t = t.replace('import { cpSync, existsSync, mkdirSync, rmSync, writeFileSync, readdirSync, statSync } from "node:fs";',
    'import fs, { cpSync, existsSync, mkdirSync, rmSync, writeFileSync, readdirSync, statSync } from "node:fs";');
  fs.writeFileSync(p, t);
  console.log("package-app patched");
}

// 2) coord2map：--seed 主种子，驱动路线/天气/建筑；保证城市感
p = "tool/coord2map.mjs";
t = fs.readFileSync(p, "utf8");
if (!t.includes("masterSeed")) {
  t = t.replace('  weatherSeed: args["weather-seed"] === undefined ? null : (Number(args["weather-seed"]) | 0),',
    '  weatherSeed: args["weather-seed"] === undefined ? null : (Number(args["weather-seed"]) | 0),\n  seed: args.seed === undefined ? null : (Number(args.seed) | 0),   // 主种子：一处定、全图复现');
  t = t.replace("  const rng = mulberry32(hashSeed(bbox));",
    `  // 主种子：--seed 优先，否则按坐标哈希（同一地点可复现）
  const masterSeed = opt.seed !== null ? opt.seed : hashSeed(bbox);
  const rng = mulberry32(masterSeed);`);
  t = t.replace("  const wSeed = opt.weatherSeed === null ? hashSeed(bbox) : opt.weatherSeed;",
    "  const wSeed = opt.weatherSeed === null ? masterSeed : opt.weatherSeed;");
  fs.writeFileSync(p, t);
  console.log("master seed added");
}
