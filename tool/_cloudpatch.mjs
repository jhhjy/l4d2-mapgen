import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const key = "  if (opt.ceiling) {";
const i = s.indexOf(key);
if (i < 0) throw new Error("ceiling not found");
const end = s.indexOf("\n  }\n", i);
if (end < 0) throw new Error("ceiling end not found");
const insertAt = end + 4;
const block = `
  // 第33批：动态云层（2D 天空之上、加法混合 + TextureScroll 漂移，默认开）
  if (opt.clouds) {
    mkdirSync(GEN_MAT_DIR, { recursive: true });
    const _cloudTex = (name, seed, rate) => {
      const vtfPath = join(GEN_MAT_DIR, name + ".vtf");
      if (!existsSync(vtfPath)) {
        const buf = buildVtf(256, 256, (u, v) => {
          const h2 = (x, y) => {
            const n = Math.sin(x * 12.9898 + y * 78.233 + seed) * 43758.5453;
            return n - Math.floor(n);
          };
          const smooth = (t) => t * t * (3 - 2 * t);
          let sum = 0, amp = 0.55, norm = 0;
          for (let o = 0; o < 4; o++) {
            const sc = 2 << o;
            const x = u * sc, y = v * sc;
            const xi = Math.floor(x), yi = Math.floor(y);
            const xf = x - xi, yf = y - yi;
            const ax = smooth(xf), ay = smooth(yf);
            const v00 = h2(xi, yi), v10 = h2(xi + 1, yi);
            const v01 = h2(xi, yi + 1), v11 = h2(xi + 1, yi + 1);
            const vx0 = v00 + (v10 - v00) * ax;
            const vx1 = v01 + (v11 - v01) * ax;
            sum += (vx0 + (vx1 - vx0) * ay) * amp;
            norm += amp;
            amp *= 0.5;
          }
          const n = sum / Math.max(0.0001, norm);
          const c = Math.max(0, Math.min(255, Math.round((n - 0.46) * 520)));
          return [c, c, Math.min(255, Math.round(c * 1.04))];
        });
        writeFileSync(vtfPath, buf);
      }
      const vmtPath = join(GEN_MAT_DIR, name + ".vmt");
      if (!existsSync(vmtPath)) {
        writeFileSync(vmtPath, [
          '"UnlitGeneric"',
          "{",
          `  "$basetexture" "coord2map/${name}"`,
          '  "$additive" 1',
          '  "$ignorez" 1',
          '  "$nofog" 1',
          '  "Proxies"',
          "  {",
          "    TextureScroll",
          "    {",
          '      textureVar $basetexture',
          `      scrollRate "${rate}"`,
          "    }",
          "  }",
          "}",
        ].join("\n"));
      }
    };
    _cloudTex("clouds_drift", 1.7, "0.004 0.0015");
    _cloudTex("clouds_drift2", 4.2, "-0.002 0.001");
    const cz1 = topZ + Math.round((skyTop - topZ) * 0.55);
    const cz2 = topZ + Math.round((skyTop - topZ) * 0.72);
    doc.box(gx0 - 256, gy0 - 256, cz1, gx1 + 256, gy1 + 256, cz1 + 8, { top: "coord2map/clouds_drift", side: "TOOLS/TOOLSNODRAW", bottom: "coord2map/clouds_drift" });
    doc.box(gx0 - 256, gy0 - 256, cz2, gx1 + 256, gy1 + 256, cz2 + 8, { top: "coord2map/clouds_drift2", side: "TOOLS/TOOLSNODRAW", bottom: "coord2map/clouds_drift2" });
    stats.clouds = 2;
    log("动态云层：2 层（clouds_drift / clouds_drift2，TextureScroll 漂移）");
  }
`;
s = s.slice(0, insertAt) + block + s.slice(insertAt);
writeFileSync(p, s, "utf8");
console.log("cloud block inserted at", insertAt);
