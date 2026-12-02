import { readFileSync } from "node:fs";
const t = readFileSync("reports/c1m1_hotel.vmf", "utf8");
const lines = t.split(/\r?\n/);
const blocks = [];
let d = 0, s = -1;
for (let i = 0; i < lines.length; i++) {
  for (const ch of lines[i]) {
    if (ch === "{") { if (d === 0) s = i; d++; }
    else if (ch === "}") { d--; if (d === 0 && s >= 0) { blocks.push(lines.slice(s, i + 1)); s = -1; } }
  }
}
const el = blocks.filter((b) => b.join("\n").includes('"classname" "func_elevator"'));
console.log("elevator entities", el.length);
for (const b of el) {
  const txt = b.join("\n");
  console.log("lines", b.length, "solids", (txt.match(/\nsolid\n/g) || []).length);
  console.log(txt.split(/\r?\n/).filter((l) => /classname|targetname|top|bottom|speed|origin|startsound|stopsound/.test(l)).slice(0, 20).join("\n"));
}
