import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");

function replaceEntity(src, marker, replacement) {
  const i = src.indexOf(marker);
  if (i < 0) throw new Error("marker missing " + marker);
  const e = src.indexOf("});", i);
  if (e < 0) throw new Error("end missing");
  return src.slice(0, i) + replacement + src.slice(e + 3);
}

const entry = [
  'doc.prismEntity("func_door", {',
  '  angles: `0 ${yaw.toFixed(1)} 0`, spawnflags: "1280", speed: "100", distance: String(Math.round(doorW)), wait: "3",',
  '}, ensureCCW([lp0, lp1, [lp1[0] + ix * t, lp1[1] + iy * t], [lp0[0] + ix * t, lp0[1] + iy * t]]), bBase + 1, bBase + doorH, { top: "models/props_doors/doormainmetalwindow01", side: "models/props_doors/doormainmetalwindow01", bottom: "models/props_doors/doormainmetalwindow01" });',
].join("\n");
s = replaceEntity(s, 'doc.entity("prop_door_rotating", {', entry);

const cp = [
  '(() => {',
  '  let x0, y0, x1, y1;',
  '  if (best.k === "y-" || best.k === "y+") {',
  '    const wy = best.k === "y-" ? sy - half : sy + half;',
  '    x0 = sx - doorW / 2; x1 = sx + doorW / 2; y0 = wy; y1 = wy + th;',
  '  } else {',
  '    const wx = best.k === "x-" ? sx - half : sx + half;',
  '    y0 = sy - doorW / 2; y1 = sy + doorW / 2; x0 = wx; x1 = wx + th;',
  '  }',
  '  doc.brushEntity("func_door", {',
  '    targetname: "checkpoint_entrance",',
  '    angles: `0 ${doorYaw} 0`, spawnflags: "1280", speed: "100", distance: String(Math.round(doorW)), wait: "3",',
  '  }, [x0, y0, z0 + 1, x1, y1, z0 + 175], "models/props_doors/doormainmetalwindow01");',
  '})();',
].join("\n");
s = replaceEntity(s, 'doc.entity("prop_door_rotating", {', cp);
writeFileSync(p, s, "utf8");
console.log("doors -> sliding func_door");
