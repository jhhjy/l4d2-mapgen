const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");

// 1) import
if (!t.includes("terrain-proc")) {
  t = t.replace('import { buildHeights } from "./lib/terrain.mjs";',
    'import { buildHeights } from "./lib/terrain.mjs";\nimport { buildProceduralHeights } from "./lib/terrain-proc.mjs";');
}

// 2) 参数
if (!t.includes("terrainSource")) {
  t = t.replace('  terrainMode: str(args["terrain-mode"], "wedges"),',
    '  terrainSource: str(args["terrain-source"], "dem"),   // dem=真实高程 / random=程序化起伏（MC 式）\n  terrainAmp: num(args["terrain-amp"], 25),           // 程序化地形起伏幅度（米）\n  terrainFeature: num(args["terrain-feature"], 220),   // 地貌尺度（米，越大越平缓）\n  terrainMode: str(args["terrain-mode"], "wedges"),');
}

// 3) 地形分支：random 时用程序化噪声
const demStart = "      const dem = new DemSampler({ zoom: opt.terrainZoom });";
if (!t.includes("opt.terrainSource === \"random\"")) {
  t = t.replace(demStart, `      if (opt.terrainSource === "random") {
        log(\`程序化地形（种子 \${masterSeed}，幅度 \${opt.terrainAmp} m，尺度 \${opt.terrainFeature} m）\`);
        heights = buildProceduralHeights({
          rect: TRECT, cellUnits, seed: masterSeed,
          amplitude: opt.terrainAmp, featureM: opt.terrainFeature, tilt,
        });
        log(\`高程范围 \${heights.minElev.toFixed(1)} ~ \${heights.maxElev.toFixed(1)} m\`);
      } else {
${demStart}`);
  // 关闭 else 分支：在 DEM 分支的收尾处插入 }
  t = t.replace(`      }
    } catch (e) {
      log(\`⚠ 高程获取失败（\${e.message}），退回平地\`);`,
    `      }
      }
    } catch (e) {
      log(\`⚠ 高程获取失败（\${e.message}），退回平地\`);`);
}

fs.writeFileSync(p, t);
console.log("procedural terrain wired");
