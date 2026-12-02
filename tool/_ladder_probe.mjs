import { readFileSync } from "node:fs";
const b = readFileSync("D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/maps/c2m1_highway.bsp");
const L = 12;
const ofs = b.readUInt32LE(L), len = b.readUInt32LE(L + 4);
const t = b.subarray(ofs, ofs + len).toString("latin1");
let i = 0, n = 0;
while ((i = t.indexOf('"classname" "func_simpleladder"', i)) >= 0 && n < 2) {
  const start = Math.max(0, t.lastIndexOf("entity", i));
  const end = Math.min(t.length, i + 600);
  console.log("----");
  console.log(t.slice(start, end));
  i += 10; n++;
}
