import { writeFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";
import { buildVtf } from "./vtf.mjs";

// 第33批修正：上一版把云做成“大灰色棋盘板”，原因是加法纹理整体太亮 + 多帧 VTF 不被正确解码。
// 改为：单帧 VTF（只用已验证的 buildVtf）+ 低覆盖率（大部分纯黑，只有云峰是白的）+
// 两层 func_rotating 缓慢旋转 → 云层在天空上缓慢漂移（动态），不依赖材质代理。
function makeCloudVtf(seed) {
  // 大团软云：只叠加 6 个随机高斯云团（无网格结构），黑底 → 加法混合下透明
  const rnd = (() => { let s = Math.floor(seed * 9973) >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; })();
  const blobs = [];
  for (let i = 0; i < 7; i++) {
    blobs.push({ x: rnd(), y: rnd(), r: 0.16 + rnd() * 0.22, a: 0.6 + rnd() * 0.8 });
  }
  return buildVtf(256, 256, (u, v) => {
    let val = 0;
    for (const b of blobs) {
      let dx = Math.abs(u - b.x); dx = Math.min(dx, 1 - dx);
      let dy = Math.abs(v - b.y); dy = Math.min(dy, 1 - dy);
      val += b.a * Math.exp(-(dx * dx + dy * dy) / (b.r * b.r));
    }
    const c = Math.max(0, Math.min(255, Math.round(Math.max(0, val - 0.55) * 320)));
    return [c, c, Math.min(255, Math.round(c * 1.05))];
  });
}
export function ensureCloudMaterials(dir) {
  mkdirSync(dir, { recursive: true });
  const defs = [
    ["clouds_drift", 1.7],
    ["clouds_drift2", 4.2],
  ];
  for (const [name, seed] of defs) {
    writeFileSync(join(dir, name + ".vtf"), makeCloudVtf(seed));
    writeFileSync(join(dir, name + ".vmt"), [
      '"UnlitGeneric"',
      "{",
      '  "$basetexture" "coord2map/' + name + '"',
      '  "$additive" 1',
      '  "$ignorez" 1',
      '  "$nofog" 1',
      '  "$basetexturetransform" "center 0.5 0.5 scale 0.16 0.16 rotate 8 translate 0 0"',
      "}",
    ].join("\n"));
  }
}

export function addCloudLayers(doc, b) {
  const { gx0, gy0, gx1, gy1, topZ, skyTop } = b;
  const cx = (gx0 + gx1) / 2, cy = (gy0 + gy1) / 2;
  const layers = [
    { z: topZ + Math.round((skyTop - topZ) * 0.55), mat: "coord2map/clouds_drift", speed: 0.35, half: 1.35 },
    { z: topZ + Math.round((skyTop - topZ) * 0.72), mat: "coord2map/clouds_drift2", speed: -0.22, half: 1.55 },
  ];
  for (const L of layers) {
    const hx = Math.round((gx1 - gx0) * L.half / 2);
    const hy = Math.round((gy1 - gy0) * L.half / 2);
    const quad = [
      [cx - hx, cy - hy],
      [cx + hx, cy - hy],
      [cx + hx, cy + hy],
      [cx - hx, cy + hy],
    ];
    doc.prismEntity("func_rotating", {
      origin: `${cx.toFixed(2)} ${cy.toFixed(2)} ${L.z.toFixed(2)}`,
      maxspeed: String(L.speed),
      spawnflags: "1",
    }, quad, L.z, L.z + 4, { top: L.mat, side: "TOOLS/TOOLSNODRAW", bottom: L.mat });
  }
}

