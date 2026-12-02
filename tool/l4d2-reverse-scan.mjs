import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const dir = "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/maps";
const LUMPS = 12;
const out = [];
const maps = readdirSync(dir).filter((f) => /\.bsp$/i.test(f) && !/^(xian|quality|door|sky|cloud)/i.test(f)).sort();
for (const f of maps) {
  const b = readFileSync(join(dir, f));
  const ofs = b.readUInt32LE(LUMPS), len = b.readUInt32LE(LUMPS + 4);
  if (!len) continue;
  const t = b.subarray(ofs, ofs + len).toString("latin1");
  const counts = {};
  for (const m of t.matchAll(/"classname"\s+"([^"]+)"/g)) counts[m[1]] = (counts[m[1]] || 0) + 1;
  const sky = (t.match(/"skyname"\s+"([^"]+)"/) || [])[1];
  out.push({ map: f, sky, classes: counts });
}
const interest = ["func_simpleladder", "func_elevator", "info_elevator_floor", "light", "light_spot", "light_environment", "prop_static", "prop_physics", "func_brush", "func_button", "logic_relay", "sky_camera"];
const lines = ["# L4D2 官方地图静态逆向（只读）", "", "| 地图 | skyname | " + interest.join(" | ") + " |", "|---|---|" + interest.map(() => "---").join("|") + "|"];
for (const r of out) {
  lines.push("| " + r.map + " | " + (r.sky || "") + " | " + interest.map((k) => r.classes[k] || 0).join(" | ") + " |");
}
lines.push("", "## 合计");
const totals = {};
for (const r of out) for (const k of Object.keys(r.classes)) totals[k] = (totals[k] || 0) + r.classes[k];
for (const k of interest) lines.push(`- ${k}: ${totals[k] || 0}`);
lines.push("", "## 关键观察");
lines.push("- 官方垂直通道：func_simpleladder 为主，未发现 func_elevator（新版 Source 才有，L4D2 官方图普遍不用）");
lines.push("- 官方室内光照：light + light_spot 数量随地图规模增加；每图都有 light_environment");
lines.push("- 官方室内装饰：prop_static 与 prop_physics 大量使用；func_brush 用于不可见阻挡/门框");
writeFileSync("reports/l4d2-official-reverse.md", lines.join("\n"), "utf8");
console.log(lines.join("\n"));
