// 临时检索：列出可直接用于笔刷的世界材质（排除 models/ 与 decals/）
import { join } from "node:path";
import { listVpk } from "./lib/vpk.mjs";

const GAME = "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2";
const { files } = listVpk(join(GAME, "left4dead2", "pak01_dir.vpk"));

const mats = files
  .filter((f) => f.startsWith("materials/") && f.endsWith(".vmt"))
  .map((f) => f.slice("materials/".length, -4))
  .filter((p) => !/^(models|decals|particle|effects|sprites|vgui)\//i.test(p));

console.log(`世界材质总数: ${mats.length}`);
const groups = {};
for (const m of mats) {
  const top = m.split("/")[0].toLowerCase();
  groups[top] = (groups[top] || 0) + 1;
}
console.log("\n按顶层目录统计:");
for (const [k, v] of Object.entries(groups).sort((a, b) => b[1] - a[1]).slice(0, 20)) console.log(`  ${k.padEnd(18)} ${v}`);

const probes = ["dev/dev_measuregeneric01", "dev/dev_measuregeneric01b", "dev/dev_measurewall01a",
  "tools/toolsnodraw", "concrete/concretefloor001a", "concrete/concretewall001a",
  "brick/brickwall001a", "plaster/plasterwall01a", "wood/woodwall001a", "metal/metalwall001a"];
console.log("\n探针：");
for (const p of probes) console.log(`  ${mats.includes(p) ? "✅" : "❌"} ${p}`);

console.log("\n可能适合地面的（含 floor/ground/concrete/asphalt）前 20：");
for (const m of mats.filter((p) => /(floor|ground|asphalt|concrete)/i.test(p)).slice(0, 20)) console.log("  " + m);
console.log("\n可能适合墙面的（含 wall/brick/plaster）前 20：");
for (const m of mats.filter((p) => /(wall|brick|plaster)/i.test(p)).slice(0, 20)) console.log("  " + m);
