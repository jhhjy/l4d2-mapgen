import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
const lines = readFileSync(p, "utf8").split(/\r?\n/);
const i = lines.findIndex(l => l.includes("doc.wedge([corners[0], corners[2], corners[3]], base, _roadMats);"));
if (i < 0) throw new Error("road wedge marker missing");
if (!lines.some(l => l.includes("车道虚线"))) {
  const add = `        // 车道虚线 + 路缘石（优化路面观感）
        {
          const _cx = (Ax + Bx) / 2, _cy = (Ay + By) / 2;
          const _lz = H(_cx, _cy) + 3;
          doc.box(_cx - 48, _cy - 4, _lz, _cx + 48, _cy + 4, _lz + 2, { top: "coord2map/lane_mark", side: "coord2map/lane_mark", bottom: "TOOLS/TOOLSNODRAW" });
          const _cz = H(_cx, _cy) + 1;
          doc.box(_cx - 48, _cy - roadW / 2 - 4, _cz, _cx + 48, _cy - roadW / 2, _cz + 8, { top: "coord2map/curb", side: "coord2map/curb", bottom: "TOOLS/TOOLSNODRAW" });
          doc.box(_cx - 48, _cy + roadW / 2, _cz, _cx + 48, _cy + roadW / 2 + 4, _cz + 8, { top: "coord2map/curb", side: "coord2map/curb", bottom: "TOOLS/TOOLSNODRAW" });
        }`;
  lines.splice(i + 1, 0, ...add.split("\n"));
  writeFileSync(p, lines.join("\n"), "utf8");
  console.log("road markings/curbs added");
} else console.log("exists");
