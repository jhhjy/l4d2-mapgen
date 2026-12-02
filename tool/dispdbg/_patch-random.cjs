const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");

const anchor = "if (!opt.out) opt.out = join(\"maps\", `${opt.name}.vmf`);";
if (!t.includes(anchor)) { console.log("anchor missing"); process.exit(1); }

const block = `// —— 随机生图（--random）：随机挑一个有地形起伏的地点，配合随机参数直接出图 ——
//     --random-seed N 可复现；--random 会覆盖 --center / --name（除非显式给了名称）
const RANDOM_CITIES = [
  { n: "chongqing", lat: 29.5630, lon: 106.5516 },
  { n: "guilin", lat: 25.2736, lon: 110.2900 },
  { n: "lijiang", lat: 26.8721, lon: 100.2299 },
  { n: "qingdao", lat: 36.0671, lon: 120.3826 },
  { n: "xiamen", lat: 24.4798, lon: 118.0894 },
  { n: "lhasa", lat: 29.6520, lon: 91.1721 },
  { n: "xian", lat: 34.3416, lon: 108.9398 },
  { n: "chengdu", lat: 30.5728, lon: 104.0668 },
  { n: "hangzhou", lat: 30.2741, lon: 120.1551 },
  { n: "harbin", lat: 45.8038, lon: 126.5350 },
  { n: "kunming", lat: 25.0389, lon: 102.7183 },
  { n: "sanya", lat: 18.2528, lon: 109.5119 },
];
let randomInfo = null;
if (args.random) {
  const seed = args["random-seed"] !== undefined
    ? (Number(args["random-seed"]) | 0)
    : Math.floor(Math.random() * 1e9);
  const idx = Math.abs(Math.floor(Math.sin(seed + 1) * 100000)) % RANDOM_CITIES.length;
  const city = RANDOM_CITIES[idx];
  const suffix = String(seed).slice(-4);
  opt.center = [city.lat, city.lon];
  if (args.name === undefined) opt.name = \`\${city.n}_\${suffix}\`;
  randomInfo = { city, seed };
}

`;

t = t.replace(anchor, block + anchor);

// 在主流程开始时打印随机信息
const mainAnchor = "async function main() {";
t = t.replace(mainAnchor, mainAnchor + `
  if (randomInfo) {
    log(\`🎲 随机生图：\${randomInfo.city.n}（\${randomInfo.city.lat.toFixed(4)}, \${randomInfo.city.lon.toFixed(4)}），种子 \${randomInfo.seed}\`);
  }`);

fs.writeFileSync(p, t);
console.log("random mode added");
