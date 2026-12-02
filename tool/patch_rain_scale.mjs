import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
if (!s.includes("rainDensity")) {
  s = s.replace(
    '  weather: str(args.weather, "auto"),',
    '  weather: str(args.weather, "auto"),\n  rainDensity: args["rain-density"] === undefined ? null : num(args["rain-density"], 0),\n  rainScale: num(args["rain-scale"], 1),   // 雨量倍率：0.3 小雨 / 1 默认 / 2 暴雨\n  rainAlpha: args["rain-alpha"] === undefined ? null : num(args["rain-alpha"], 0),'
  );
}
const old = "    const density = p.type === 1 ? 160 : (isStorm ? 190 : 120);";
if (!s.includes("opt.rainScale")) {
  const neu = `    let density = p.type === 1 ? 160 : (isStorm ? 190 : 120);
    density = Math.max(10, Math.round(density * (opt.rainScale || 1)));
    if (opt.rainDensity) density = Math.max(1, Math.round(opt.rainDensity));
    const rainAlpha = opt.rainAlpha !== null ? Math.max(0, Math.min(255, Math.round(opt.rainAlpha))) : p.alpha;
    const rainSpeed = Math.max(0.2, opt.rainScale || 1);`;
  if (!s.includes(old)) throw new Error("density marker missing");
  s = s.replace(old, neu);
  s = s.replace("renderamt: String(p.alpha),", "renderamt: String(rainAlpha),");
  s = s.replace("minSpeed: String(p.minSpeed), maxSpeed: String(p.maxSpeed),", "minSpeed: String(Math.round(p.minSpeed * rainSpeed)), maxSpeed: String(Math.round(p.maxSpeed * rainSpeed)),");
}
writeFileSync(p, s, "utf8");
console.log("rain scale options added");
