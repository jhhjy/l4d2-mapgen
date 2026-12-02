import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const old = 'doc.box(_cx - 16, _cy - 16, z + 16, _cx + 16, _cy + 16, z + storyH, { top: "concrete/concrete_floor_01", side: "concrete/cinderwall02", bottom: "concrete/concrete_floor_01" });';
if (!s.includes("_colMat")) {
  if (!s.includes(old)) throw new Error("column box marker missing");
  const neu = `const _colMat = zone === "industrial" ? "metal/metalwall001a" : "concrete/concrete_floor_01";
                doc.box(_cx - 16, _cy - 16, z + 16, _cx + 16, _cy + 16, z + storyH, { top: _colMat, side: _colMat, bottom: _colMat });`;
  s = s.replace(old, neu);
}
// 住宅剪力墙：沿纵向每隔 512 加一道 24 厚墙，留 96 宽门洞
if (!s.includes("剪力墙")) {
  const marker = "                stats.columns = (stats.columns || 0) + 1;";
  const add = marker + `
                if (zone === "residential") {
                  // 剪力墙（分户墙），每 512u 一道，中间留 96 门洞
                  for (let _sw = _x0; _sw <= _x1; _sw += 512) {
                    const _mid = (z + storyH + z + 16) / 2;
                    doc.box(_sw - 12, _y0, z + 16, _sw + 12, (_y0 + _y1) / 2 - 48, z + storyH, { top: "concrete/cinderwall02", side: "concrete/cinderwall02", bottom: "concrete/cinderwall02" });
                    doc.box(_sw - 12, (_y0 + _y1) / 2 + 48, z + 16, _sw + 12, _y1, z + storyH, { top: "concrete/cinderwall02", side: "concrete/cinderwall02", bottom: "concrete/cinderwall02" });
                  }
                  stats.shearWalls = (stats.shearWalls || 0) + 1;
                }`;
  s = s.replace(marker, add);
}
writeFileSync(p, s, "utf8");
console.log("zone structural materials/walls patched");
