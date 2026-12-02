import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/lib/storm3d.mjs";
let s = readFileSync(p, "utf8");
const old = `  doc.entity("light", { targetname: "storm_flash", origin: \`\${cx} \${cy} \${topZ - 256}\`, _light: "255 255 255 3000", _distance: "10000", spawnflags: "1" });
  doc.entity("ambient_generic", { targetname: "storm_thunder", message: "ambient/ambience/rainscapes/thunder_close01.wav", health: "10", radius: "12000", spawnflags: "1" });`;
const neu = `  // 远、中、近三层闪电灯，模拟由远及近
  doc.entity("light", { targetname: "storm_flash_far", origin: \`\${cx + 7000} \${cy + 4000} \${topZ - 128}\`, _light: "255 255 255 1800", _distance: "20000", spawnflags: "1" });
  doc.entity("light", { targetname: "storm_flash_mid", origin: \`\${cx + 3000} \${cy + 1500} \${topZ - 256}\`, _light: "255 255 255 2600", _distance: "14000", spawnflags: "1" });
  doc.entity("light", { targetname: "storm_flash_near", origin: \`\${cx} \${cy} \${topZ - 384}\`, _light: "255 255 255 3200", _distance: "10000", spawnflags: "1" });
  doc.entity("ambient_generic", { targetname: "storm_thunder_far", message: "ambient/ambience/rainscapes/thunder_distant01.wav", health: "10", radius: "14000", spawnflags: "1" });
  doc.entity("ambient_generic", { targetname: "storm_thunder_near", message: "ambient/ambience/rainscapes/thunder_close01.wav", health: "10", radius: "10000", spawnflags: "1" });`;
const oldOut = `    ["OnTimer", "storm_flash", "TurnOn", "", "0", "-1"],
    ["OnTimer", "storm_flash", "TurnOff", "", "0.15", "-1"],
    ["OnTimer", "storm_thunder1", "PlaySound", "", "0", "-1"],
    ["OnTimer", "storm_thunder2", "PlaySound", "", "0.4", "-1"],
    ["OnTimer", "storm_thunder3", "PlaySound", "", "1.2", "-1"],`;
const newOut = `    ["OnTimer", "storm_flash_far", "TurnOn", "", "0", "-1"],
    ["OnTimer", "storm_flash_far", "TurnOff", "", "0.12", "-1"],
    ["OnTimer", "storm_thunder_far", "PlaySound", "", "0.25", "-1"],
    ["OnTimer", "storm_flash_mid", "TurnOn", "", "0.30", "-1"],
    ["OnTimer", "storm_flash_mid", "TurnOff", "", "0.45", "-1"],
    ["OnTimer", "storm_flash_near", "TurnOn", "", "0.65", "-1"],
    ["OnTimer", "storm_flash_near", "TurnOff", "", "0.85", "-1"],
    ["OnTimer", "storm_thunder_near", "PlaySound", "", "0.90", "-1"],`;
if (!s.includes(old)) throw new Error("light marker missing");
if (!s.includes(oldOut)) throw new Error("output marker missing");
s = s.replace(old, neu).replace(oldOut, newOut);
writeFileSync(p, s, "utf8");
console.log("far-to-near lightning patched");
