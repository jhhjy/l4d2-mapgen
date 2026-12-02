import { readFileSync } from "node:fs";

function ents(bspPath) {
  const b = readFileSync(bspPath);
  const o = b.readUInt32LE(12), len = b.readUInt32LE(16);
  return b.subarray(o, o + len).toString("latin1");
}

const bsp = "maps/chengdu_9860.bsp";
const t = ents(bsp);
const count = (re) => (t.match(re) || []).length;
const vmf = readFileSync("maps/chengdu_9860.vmf", "utf8");
const vcount = (s) => (vmf.match(new RegExp(s, "g")) || []).length;

const checks = [
  ["玩家出生点", count(/"classname" "info_player_start"/g) >= 1],
  ["安全屋/检查点", count(/checkpoint|rescue_room|safehouse/gi) >= 2],
  ["武器/补给点", count(/"classname" "weapon_item_spawn"/g) >= 8],
  ["尸潮触发", count(/trigger_horde|info_zombie_spawn/gi) >= 5],
  ["掩体/路障", count(/cover|barricade|wood_crate/gi) >= 10],
  ["地铁站厅", vcount("park_meter") >= 8 && vcount("trainstation_bench001") >= 4],
  ["地铁售票/商铺", vcount("vending_machine") >= 4],
  ["地铁通风井", count(/subway|vent/gi) >= 1],
  ["屋顶天桥", vcount("roof_bridge") >= 3],
  ["河流/水面", vcount("urbanwater_river") >= 1],
  ["桥梁", vcount("river_bridge") >= 1],
  ["室内房间/家具", vcount("models/props_interiors") >= 20],
  ["填充楼家具", vcount("wood_crate001a|vending_machine|desk_metal|bed.mdl") >= 10],
  ["VScript", count(/logic_script/g) >= 1],
  ["天气", vcount("func_precipitation") >= 1],
];
for (const [name, ok] of checks) console.log(ok ? "✅" : "❌", name);
console.log("BSP entities bytes", t.length);
