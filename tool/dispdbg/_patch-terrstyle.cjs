// 给程序化地形加"风格"（山地/盆地/河谷/平原）+ 独立地形种子
const fs = require("fs");

// ---- 1) terrain-proc.mjs：支持 style / terrainSeed ----
let p = "tool/lib/terrain-proc.mjs";
let t = fs.readFileSync(p, "utf8");
if (!t.includes("style")) {
  t = t.replace(
    "export function buildProceduralHeights({ rect, cellUnits = 512, seed = 1, amplitude = 25, featureM = 220, tilt = null }) {",
    `export const TERRAIN_STYLES = ["mountain", "basin", "valley", "plain"];

export function buildProceduralHeights({ rect, cellUnits = 512, seed = 1, amplitude = 25, featureM = 220, tilt = null, style = "mountain", valleyAngle = 0 }) {`
  );
  // 在 fbm 采样处按风格变换
  t = t.replace(
    `      const n = fbm(gx(i) * scale, gy(j) * scale, seed, 4);   // -1..1
      const v = n * ampU;`,
    `      let n = fbm(gx(i) * scale, gy(j) * scale, seed, 4);   // -1..1
      if (style === "mountain") {
        // 山脊：把噪声折起来，形成尖锐山脊 + 低洼谷地
        n = 1 - Math.abs(n) * 1.6;          // 0..1 左右
        n = n * n * 1.4 - 0.35;
      } else if (style === "basin") {
        // 盆地：中间低、四周高
        n = -Math.abs(n) * 1.1 + 0.45;
      } else if (style === "valley") {
        // 河谷：沿某一方向切一条槽
        const ca = Math.cos(valleyAngle), sa = Math.sin(valleyAngle);
        const px = gx(i), py = gy(j);
        const across = Math.abs(-sa * px + ca * py);
        const trough = Math.exp(-Math.pow(across / (featureM * 0.9 * 39.37), 2));
        n = n * 0.55 - trough * 0.85;
      } else {
        n = n * 0.25;                        // 平原：几乎平
      }
      const v = n * ampU;`
  );
  fs.writeFileSync(p, t);
  console.log("terrain-proc: styles added");
}

// ---- 2) coord2map：参数 + 选择 + 日志 ----
p = "tool/coord2map.mjs";
t = fs.readFileSync(p, "utf8");
if (!t.includes("terrainStyle")) {
  t = t.replace('  terrainAmp: num(args["terrain-amp"], 25),',
    '  terrainStyle: str(args["terrain-style"], "auto"),   // auto|mountain|basin|valley|plain\n  terrainAmp: num(args["terrain-amp"], 25),');
  t = t.replace('  terrainFeature: num(args["terrain-feature"], 220),',
    '  terrainFeature: num(args["terrain-feature"], 220),\n  terrainSeed: args["terrain-seed"] === undefined ? null : (Number(args["terrain-seed"]) | 0),');

  t = t.replace('        log(`程序化地形（种子 ${masterSeed}，幅度 ${opt.terrainAmp} m，尺度 ${opt.terrainFeature} m）`);',
    `        const tSeed = opt.terrainSeed !== null ? opt.terrainSeed : masterSeed;
        const stylePick = opt.terrainStyle === "auto"
          ? ["mountain", "basin", "valley", "plain"][Math.abs(Math.floor(Math.sin(tSeed + 7) * 100000)) % 4]
          : opt.terrainStyle;
        log(\`程序化地形（风格 \${stylePick}，种子 \${tSeed}，幅度 \${opt.terrainAmp} m，尺度 \${opt.terrainFeature} m）\`);`);

  t = t.replace(`          rect: TRECT, cellUnits, seed: masterSeed,
          amplitude: opt.terrainAmp, featureM: opt.terrainFeature, tilt,`,
    `          rect: TRECT, cellUnits, seed: tSeed, style: stylePick,
          amplitude: opt.terrainAmp, featureM: opt.terrainFeature, tilt,
          valleyAngle: (tSeed % 628) / 100,`);
  fs.writeFileSync(p, t);
  console.log("coord2map: terrain style wired");
}
