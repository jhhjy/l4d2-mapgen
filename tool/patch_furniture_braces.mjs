import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
const lines = readFileSync(p, "utf8").split(/\r?\n/);
const out = [];
for (let i = 0; i < lines.length; i++) {
  out.push(lines[i]);
  if (lines[i].includes("stats.groundFurniture =") || lines[i].includes("stats.floorFurniture =")) {
    // 跳过紧随其后的多余闭合括号（原来 for 循环留下的）
    if (i + 1 < lines.length && lines[i + 1].trim() === "}" && i + 2 < lines.length && lines[i + 2].trim() === "}") {
      i++;
    }
  }
}
writeFileSync(p, out.join("\n"), "utf8");
console.log("fixed extra braces");
