import { readFileSync, statSync } from "node:fs";
import { createHash } from "node:crypto";
import { listVpk, extractFile } from "./lib/vpk.mjs";
const vpk = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/addons/xian_8548.vpk";
const localBsp = "maps/xian_8548.bsp";
const data = extractFile(vpk, "maps/xian_8548.bsp").data;
const local = readFileSync(localBsp);
console.log("bspMatch", data.equals(local), "len", data.length, "md5", createHash("md5").update(data).digest("hex").slice(0, 12));
const lumpOff = data.readUInt32LE(4), lumpLen = data.readUInt32LE(8);
const ent = data.subarray(lumpOff, lumpOff + lumpLen).toString("latin1");
console.log("BSP entities: sky_camera=", (ent.match(/"classname" "sky_camera"/g) || []).length,
  "func_water=", (ent.match(/"classname" "func_water"/g) || []).length,
  "info_player_start=", (ent.match(/"classname" "info_player_start"/g) || []).length,
  "prop_door_rotating=", (ent.match(/"classname" "prop_door_rotating"/g) || []).length);
console.log("vpk sizes local/addon", statSync("maps/xian_8548.vpk").size, statSync(vpk).size);

