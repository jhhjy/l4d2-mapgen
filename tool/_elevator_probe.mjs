import { readFileSync } from "node:fs";
const b = readFileSync("D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/maps/c1m1_hotel.bsp");
const L = 12;
const ofs = b.readUInt32LE(L), len = b.readUInt32LE(L + 4);
const t = b.subarray(ofs, ofs + len).toString("latin1");
const ents = [];
let i = 0, d = 0, start = -1;
for (; i < t.length; i++) {
  const c = t[i];
  if (c === "{") { if (d === 0) start = i; d++; }
  else if (c === "}") { d--; if (d === 0 && start >= 0) { ents.push(t.slice(start + 1, i)); start = -1; } }
}
function cls(body) { const m = body.match(/"classname"\s+"([^"]+)"/); return m && m[1]; }
let shown = 0;
for (const body of ents) {
  const c = cls(body);
  if (!["func_elevator", "info_elevator_floor", "func_button", "logic_relay"].includes(c)) continue;
  if (c === "func_button" && !/elevator|Elevator|MoveToFloor/i.test(body)) continue;
  if (c === "logic_relay" && !/elevator|Elevator/i.test(body)) continue;
  console.log("=====", c);
  console.log(body.split(/\r?\n/).filter((l) => l.trim() && !/"(hammerid|id)"/.test(l)).slice(0, 45).join("\n"));
  if (++shown > 20) break;
}
