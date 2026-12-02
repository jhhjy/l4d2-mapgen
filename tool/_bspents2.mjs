import { readFileSync } from "node:fs";
for (const p of ["D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/maps/c2m1_highway.bsp", "maps/sky_test_2d.bsp", "maps/xian_8548.bsp"]) {
  const b = readFileSync(p);
  const off = b.readUInt32LE(8), len = b.readUInt32LE(12);
  const t = b.subarray(off, off + len).toString("latin1");
  console.log(p, "len", len, "skyname", (t.match(/"skyname"\s+"([^"]+)"/) || [])[1], "sky_camera", t.includes("sky_camera"));
}
