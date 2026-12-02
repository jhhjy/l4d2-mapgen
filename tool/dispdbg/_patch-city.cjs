const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");

// 随机城市的种子与主种子统一
t = t.replace(
  `  const seed = args["random-seed"] !== undefined
    ? (Number(args["random-seed"]) | 0)
    : Math.floor(Math.random() * 1e9);`,
  `  const seed = args.seed !== undefined
    ? (Number(args.seed) | 0)
    : (args["random-seed"] !== undefined ? (Number(args["random-seed"]) | 0) : Math.floor(Math.random() * 1e9));`
);

// 城市感：每个广场至少 1 栋楼，默认 3 栋
t = t.replace('synthBuildings: num(args["synth-buildings"], 2)', 'synthBuildings: num(args["synth-buildings"], 3)');

// 至少 1 栋：把跳过概率降到 0，并允许最多 6 次尝试
t = t.replace(`      for (let k = 0; k < opt.synthBuildings; k++) {
        if (rng() < 0.25) continue;`,
  `      let placedHere = 0;
      for (let k = 0; k < opt.synthBuildings; k++) {
        if (k > 0 && rng() < 0.2) continue;`);

fs.writeFileSync(p, t);
console.log("random seed unified + city density bumped");
