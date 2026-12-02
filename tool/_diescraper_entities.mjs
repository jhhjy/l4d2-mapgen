import { readFileSync } from "node:fs";
const t = readFileSync("reports/diescraper/vmf/l4d2_diescraper1_apartment_36.vmf", "utf8");
const lines = t.split(/\r?\n/);
function entities() {
  const out = [];
  for (let i = 0; i < lines.length; i++) {
    if (lines[i].trim() !== "entity") continue;
    let d = 0, k = i; const body = [];
    for (; k < lines.length; k++) {
      for (const ch of lines[k]) { if (ch === "{") d++; else if (ch === "}") d--; }
      body.push(lines[k]);
      if (k > i && d <= 0) break;
    }
    i = k;
    out.push(body.join("\n"));
  }
  return out;
}
const ents = entities();
for (const cls of ["func_elevator", "info_elevator_floor", "func_button", "logic_relay", "prop_door_rotating", "func_door"]) {
  const sel = ents.filter((e) => e.includes(`"classname" "${cls}"`)).slice(0, 2);
  for (const e of sel) {
    console.log("##", cls);
    console.log(e.split(/\r?\n/).filter((l) => /classname|targetname|origin|top|bottom|speed|On|parentname|model|angles|spawnflags/.test(l)).join("\n"));
  }
}
