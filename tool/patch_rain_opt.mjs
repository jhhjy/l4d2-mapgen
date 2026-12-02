import { readFileSync, writeFileSync } from "node:fs";

// 1) 雨体积只放在屋顶上方，避免横穿室内 + 减少体积
{
  const p = "tool/coord2map.mjs";
  let s = readFileSync(p, "utf8");
  const old = '}, [tx, ty, terrainBottom, x1, y1, topZ], "TOOLS/TOOLSNODRAW");';
  const neu = '}, [tx, ty, topZ - 384, x1, y1, topZ], "TOOLS/TOOLSNODRAW");';
  if (!s.includes(neu)) {
    if (!s.includes(old)) throw new Error("precip brush marker not found");
    s = s.replace(old, neu);
  }
  s = s.replace('const density = p.type === 1 ? 150 : (isStorm ? 160 : 90);', 'const density = p.type === 1 ? 160 : (isStorm ? 190 : 120);');
  writeFileSync(p, s, "utf8");
  console.log("patched precip volume/density");
}

// 2) 小雨更可见：alpha/速度略调
{
  const p = "tool/lib/weather.mjs";
  let s = readFileSync(p, "utf8");
  s = s.replace('precip: { type: 0, color: [96, 104, 118], alpha: 120, minSpeed: 420, maxSpeed: 900 }',
    'precip: { type: 0, color: [112, 122, 138], alpha: 165, minSpeed: 520, maxSpeed: 1050 }');
  writeFileSync(p, s, "utf8");
  console.log("patched rain visibility");
}
