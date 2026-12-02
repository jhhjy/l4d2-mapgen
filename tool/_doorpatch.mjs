import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");

function replaceBlock(src, marker, replacement) {
  const i = src.indexOf(marker);
  if (i < 0) throw new Error("marker missing: " + marker);
  const endMarker = "});";
  const e = src.indexOf(endMarker, i);
  if (e < 0) throw new Error("end missing for " + marker);
  return src.slice(0, i) + replacement + src.slice(e + endMarker.length);
}

const entry = [
  'doc.entity("prop_door_rotating", {',
  '  model: "models/props_doors/checkpoint_door_02.mdl",',
  '  origin: `${r2(dcx)} ${r2(dcy)} ${r2(bBase + 1)}`,',
  '  angles: `0 ${yaw.toFixed(1)} 0`,',
  '  spawnflags: "8192", speed: "100", distance: "90",',
  '});',
].join("\n");
s = replaceBlock(s, 'doc.prismEntity("func_door_rotating", {', entry);

const cp = [
  'doc.entity("prop_door_rotating", {',
  '  model: "models/props_doors/checkpoint_door_02.mdl",',
  '  targetname: "checkpoint_entrance",',
  '  origin: `${r2(best.k === "x-" ? sx - half : best.k === "x+" ? sx + half : sx)} ${r2(best.k === "y-" ? sy - half : best.k === "y+" ? sy + half : sy)} ${r2(z0 + 1)}`,',
  '  angles: `0 ${doorYaw} 0`, spawnflags: "8192", speed: "100", distance: "90",',
  '});',
].join("\n");
s = replaceBlock(s, 'doc.brushEntity("func_door_rotating", {', cp);

writeFileSync(p, s, "utf8");
console.log("doors patched to checkpoint model at center");
