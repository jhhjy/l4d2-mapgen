import { readFileSync, writeFileSync } from "node:fs";
const t = readFileSync("reports/diescraper/vmf/l4d2_diescraper1_apartment_36.vmf", "utf8");
const parts = t.split(/\nentity\n/).slice(1).map((p) => "entity\n" + p);
const keep = [];
for (const e of parts) {
  const cls = (e.match(/"classname"\s+"([^"]+)"/) || [])[1] || "";
  const target = (e.match(/"targetname"\s+"([^"]+)"/) || [])[1] || "";
  if (cls === "func_elevator" && /apartment_elevator/.test(target)) keep.push(e);
  else if (cls === "info_elevator_floor" && /^(top|bottom)$/.test(target)) keep.push(e);
  else if (cls === "func_button" && /apartment_elevator/.test(target)) keep.push(e);
  else if (cls === "func_door" && /apartment_elevator/.test(target)) keep.push(e);
}
writeFileSync("tool/prefabs/elevator_diescraper.txt", keep.join("\n"), "utf8");
console.log("entities", keep.length, "bytes", keep.join("\n").length);
