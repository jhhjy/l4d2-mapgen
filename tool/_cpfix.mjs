import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
const lines = readFileSync(p, "utf8").split(/\r?\n/);
const start = lines.findIndex((l) => l.includes("// Checkpoint 标准件"));
const end = lines.findIndex((l, i) => i > start && l.includes("// —— 救援房间"));
if (start < 0 || end < 0) throw new Error("checkpoint region markers not found: " + start + "," + end);
const block = [
  "      // Checkpoint 标准件（第13批 P0-83）：官方 checkpoint 门模型居中 + info_landmark",
  "      {",
  '        const doorYaw = best.k === "x+" ? 0 : best.k === "x-" ? 180 : best.k === "y+" ? 90 : 270;',
  '        const _dcx = best.k === "x-" ? sx - half : best.k === "x+" ? sx + half : sx;',
  '        const _dcy = best.k === "y-" ? sy - half : best.k === "y+" ? sy + half : sy;',
  '        doc.entity("prop_door_rotating", {',
  '          model: "models/props_doors/checkpoint_door_02.mdl",',
  '          targetname: "checkpoint_entrance",',
  "          origin: `${r2(_dcx)} ${r2(_dcy)} ${r2(z0 + 1)}`,",
  "          angles: `0 ${doorYaw} 0`, spawnflags: \"8192\", speed: \"100\", distance: \"90\",",
  "        });",
  '        doc.entity("info_landmark", {',
  '          targetname: "checkpoint_landmark",',
  "          origin: `${r2(sx)} ${r2(sy)} ${r2(z0 + 4)}`,",
  "        });",
  "        stats.checkpointDoors = (stats.checkpointDoors || 0) + 1;",
  '        stats.doorRecords.push({ kind: "checkpoint", ox: _dcx, oy: _dcy, width: doorW, hinge: "center", spawnflags: 8192 });',
  "      }",
  "      shelterSpots.push([sx, sy]);",
  "      stats.shelters = (stats.shelters || 0) + 1;",
  "",
];
const out = [...lines.slice(0, start), ...block, ...lines.slice(end)];
writeFileSync(p, out.join("\n"), "utf8");
console.log("checkpoint region rebuilt", start, end);
