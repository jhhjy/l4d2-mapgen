// tool/dispdbg/extract-disp.mjs —— 从 SDK 成品地图里抽出"已知能被 vbsp 接受"的
// 位移面（dispinfo）笔刷，单独包成最小地图，作为合法样本。
//
// 注意：本脚本**不**调用 vbsp（沙箱下 node 管道捕获子进程输出会 EPERM）。
// 生成后用 PowerShell 循环编译，见 run-ref.ps1。
//
// 用法: node tool/dispdbg/extract-disp.mjs [--power 3] [--n 6]
import fs from "node:fs";
import path from "node:path";

const ROOT = path.resolve(import.meta.dirname, "..", "..");
const OUT = path.join(ROOT, "maps", "dispdbg", "ref");
const GAME = "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2";

const argv = process.argv.slice(2);
const arg = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const wantPower = Number(arg("--power", 3));
const wantN = Number(arg("--n", 6));
const SRC = path.join(GAME, "sdk_content", "mapsrc", arg("--src", "styleguide_swamp.vmf"));

fs.mkdirSync(OUT, { recursive: true });

/** 按大括号配对，抽出所有 `name { ... }` */
function blocks(text, name) {
  const out = [];
  const re = new RegExp(`(^|[\\s}])${name}\\s*\\{`, "gm");
  let m;
  while ((m = re.exec(text))) {
    const start = text.indexOf(name, m.index);
    let j = text.indexOf("{", start);
    let depth = 0;
    for (; j < text.length; j++) {
      const ch = text[j];
      if (ch === "{") depth++;
      else if (ch === "}") { depth--; if (!depth) break; }
    }
    out.push(text.slice(start, j + 1));
  }
  return out;
}

/** 数某一组有多少行 row */
function rowCount(sideText, key) {
  const i = sideText.indexOf(`\n\t\t\t\t${key}\n`);
  if (i < 0) return 0;
  const seg = sideText.slice(i, i + 20000);
  const end = seg.indexOf("\t\t\t\t}");
  return (seg.slice(0, end).match(/"row\d+"/g) || []).length;
}

const raw = fs.readFileSync(SRC, "utf8");
const solids = blocks(raw, "solid").filter((b) => b.includes("dispinfo"));
console.log("源:", path.basename(SRC), "| 笔刷总数:", blocks(raw, "solid").length, "| 含 dispinfo:", solids.length);

const cands = [];
for (const sb of solids) {
  const sides = blocks(sb, "side");
  const dispSide = sides.find((s) => s.includes("dispinfo"));
  if (!dispSide) continue;
  const power = Number((dispSide.match(/"power"\s*"(\d+)"/) || [])[1]);
  if (power !== wantPower) continue;
  const plane = (dispSide.match(/"plane"\s*"([^"]+)"/) || [])[1] || "";
  const pts = [...plane.matchAll(/\(([-\d.\s]+)\)/g)].map((x) => x[1].trim().split(/\s+/).map(Number));
  if (pts.length < 3) continue;
  // 四边形第 4 点：由 plane 三点补出（两向量和）
  const [a, b, c] = pts;
  const d = [a[0] + c[0] - b[0], a[1] + c[1] - b[1], a[2] + c[2] - b[2]];
  const spanX = Math.max(Math.abs(b[0] - a[0]) + Math.abs(c[0] - a[0]), Math.abs(c[0] - b[0]));
  const spanY = Math.abs(b[1] - a[1]) + Math.abs(c[1] - a[1]);
  const spanZ = Math.abs(b[2] - a[2]) + Math.abs(c[2] - a[2]);
  cands.push({
    sb, dispSide, power, pts, d,
    span: Math.max(spanX, spanY, spanZ),
    counts: ["normals", "distances", "offsets", "offset_normals", "alphas", "triangle_tags"]
      .map((k) => `${k}=${rowCount(dispSide, k)}`).join(" "),
  });
}

cands.sort((x, y) => x.span - y.span);
console.log(`power=${wantPower} 候选 ${cands.length} 个（按面尺寸升序）`);
cands.slice(0, wantN).forEach((c2, i) => {
  console.log(`  #${i} span=${c2.span.toFixed(0)} ${c2.counts} 面数=${blocks(c2.sb, "side").length}`);
});

const wrap = (solidText) => `versioninfo
{
	"editorversion" "400"
	"editorbuild" "8860"
	"mapversion" "1"
	"formatversion" "100"
	"prefab" "0"
}
visgroups
{
}
viewsettings
{
}
world
{
	"id" "1"
	"classname" "worldspawn"
	"skyname" "sky_l4d_c1_1"
${solidText}
}
cameras
{
}
cordon
{
	"active" "0"
}
`;

const manifest = [];
for (let i = 0; i < Math.min(wantN, cands.length); i++) {
  const c2 = cands[i];
  const name = `p${wantPower}_${c2.span.toFixed(0)}_${i}`;
  fs.writeFileSync(path.join(OUT, name + ".vmf"), wrap(c2.sb));
  // 同时存一份纯 solid，便于后续对照/改写
  fs.writeFileSync(path.join(OUT, name + ".solid.txt"), c2.sb);
  manifest.push({ name, span: c2.span, counts: c2.counts });
}
fs.writeFileSync(path.join(OUT, "manifest.json"), JSON.stringify(manifest, null, 1));
console.log("已写出:", manifest.map((m) => m.name).join(", "));
