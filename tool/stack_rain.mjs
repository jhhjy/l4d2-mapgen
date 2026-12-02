import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/lib/storm3d.mjs";
let s = readFileSync(p, "utf8");
const old = `  // 全图雨体积
  doc.brushEntity("func_precipitation", { targetname: "rain", preciptype: "6", rendercolor: "47 47 47", renderamt: "100", minSpeed: "25", maxSpeed: "35" }, [x0, y0, 48, x1, y1, Math.max(2048, topZ)], "TOOLS/TOOLSTRIGGER");`;
const neu = `  // 全图暴雨：叠 3 层雨体积提高密度
  for (let i = 0; i < 3; i++) {
    doc.brushEntity("func_precipitation", { targetname: "rain", preciptype: "6", rendercolor: "47 47 47", renderamt: "100", minSpeed: "25", maxSpeed: "35" }, [x0, y0, 48, x1, y1, Math.max(2048, topZ)], "TOOLS/TOOLSTRIGGER");
  }`;
if (s.includes(old)) { writeFileSync(p, s.replace(old, neu), "utf8"); console.log("stacked"); }
else console.log("marker missing");
