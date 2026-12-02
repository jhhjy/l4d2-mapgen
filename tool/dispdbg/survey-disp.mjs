// 统计 SDK 参考 VMF 里 dispinfo 块的字段/行数规律（按 power 分组）
import fs from "node:fs";
import path from "node:path";

const files = [
  "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/sdk_content/mapsrc/styleguide_semiurban.vmf",
  "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/sdk_content/mapsrc/styleguide_swamp.vmf",
  "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/sdk_content/mapsrc/styleguide_urban.vmf",
  "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/sdk_content/mapsrc/instance/prop_swamphouse04.vmf",
  "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/sdk_content/mapsrc/instance/prop_swamphouse01.vmf",
  "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/sdk_content/mapsrc/Your_First_L4D_Level_Tutorial/tutorial06b_complete.vmf",
];

const keys = ["normals", "distances", "offsets", "offset_normals", "alphas", "triangle_tags", "allowed_verts"];

function blocks(t, name) {
  const out = [];
  let i = 0;
  while ((i = t.indexOf(name, i)) >= 0) {
    const s = t.indexOf("{", i);
    let depth = 0, e = s;
    for (; e < t.length; e++) {
      if (t[e] === "{") depth++;
      else if (t[e] === "}") { depth--; if (!depth) break; }
    }
    out.push(t.slice(i, e + 1));
    i = e + 1;
  }
  return out;
}

const stats = new Map();
for (const p of files) {
  if (!fs.existsSync(p)) { console.log("missing", p); continue; }
  const t = fs.readFileSync(p, "utf8");
  const bs = blocks(t, "dispinfo");
  let shown = false;
  for (const blk of bs) {
    const power = (blk.match(/"power"\s*"(\d+)"/) || [])[1];
    const sig = {};
    for (const k of keys) {
      const re = new RegExp('"' + k + '"\\s*\\{([\\s\\S]*?)\\n\\s*\\}');
      const m = blk.match(re);
      if (!m) { sig[k] = "MISSING"; continue; }
      const rows = [...m[1].matchAll(/"([^"]+)"\s*"([^"]*)"/g)].map((x) => x[2].trim().split(/\s+/).filter(Boolean).length);
      sig[k] = rows.length + "x" + [...new Set(rows)].join("/");
    }
    const key = "power" + power + " " + JSON.stringify(sig);
    const e = stats.get(key) || { count: 0, sample: blk };
    e.count++;
    stats.set(key, e);
    if (!shown && power === "3") {
      console.log("== power3 样例（" + path.basename(p) + "）==\n" + blk.slice(0, 4200) + "\n...");
      shown = true;
    }
  }
  console.log("== " + path.basename(p) + " dispinfo=" + bs.length);
}
console.log("\n== 形状统计 ==");
for (const [k, v] of stats) console.log(k, " count=" + v.count);
