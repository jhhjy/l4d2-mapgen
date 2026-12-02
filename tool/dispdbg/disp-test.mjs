// 位移面（dispinfo）VMF 对照实验：用 SDK 里的 Hammer 成品 VMF 当模板，
// 逐项验证 vbsp 到底要求哪些块/什么行数，从而定位 dispSolid() 崩溃原因。
// 用法: node tool/dispdbg/disp-test.mjs [只跑某一个变体名]
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";

const ROOT = path.resolve(import.meta.dirname, "..", "..");
const OUT = path.join(ROOT, "maps", "dispdbg");
const GAME = "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2";
const L4D2 = path.join(GAME, "left4dead2");
const VBSP = path.join(GAME, "bin", "vbsp.exe");
fs.mkdirSync(OUT, { recursive: true });

const X0 = -256, X1 = 256, Y0 = -256, Y1 = 256, Z0 = -128, ZTOP = 0;
const N = 9; // power 3
const MAT = "coord2map/grass";

// 高度场：9x9，几个起伏（单位 units）
function heights() {
  const h = [];
  for (let r = 0; r < N; r++) {
    const row = [];
    for (let c = 0; c < N; c++) {
      const dx = (c - 4) / 4, dy = (r - 4) / 4;
      row.push(Math.round(48 * Math.exp(-(dx * dx + dy * dy) * 1.2) + 6 * Math.sin(c * 0.9 + r)));
    }
    h.push(row);
  }
  return h;
}
const H = heights();

const V3 = (p) => `(${p[0]} ${p[1]} ${p[2]})`;

function sides(dispExtra) {
  // 直接照抄 maps/t5_v1_pure_uv.vmf 里已经能过 brush 解析的 5 个面（绕序经过实测）
  const planes = [
    `(${X0} ${Y0} ${Z0}) (${X1} ${Y1} ${Z0}) (${X0} ${Y1} ${Z0})`, // 底 -> +Z（朝笔刷内）
    `(${X0} ${Y0} ${Z0}) (${X1} ${Y0} ${ZTOP}) (${X1} ${Y0} ${Z0})`, // y-
    `(${X1} ${Y0} ${Z0}) (${X1} ${Y1} ${ZTOP}) (${X1} ${Y1} ${Z0})`, // x+
    `(${X1} ${Y1} ${Z0}) (${X0} ${Y1} ${ZTOP}) (${X0} ${Y1} ${Z0})`, // y+
    `(${X0} ${Y1} ${Z0}) (${X0} ${Y0} ${ZTOP}) (${X0} ${Y0} ${Z0})`, // x-
  ];
  const L = [];
  for (const pl of planes) {
    L.push(`\t\tside\n\t\t{\n\t\t\t"id" "${id()}"\n\t\t\t"plane" "${pl}"\n\t\t\t"material" "${MAT}"\n\t\t\t"uaxis" "[1 0 0 0] 0.25"\n\t\t\t"vaxis" "[0 -1 0 0] 0.25"\n\t\t\t"rotation" "0"\n\t\t\t"lightmapscale" "16"\n\t\t\t"smoothing_groups" "0"\n\t\t}`);
  }
  // 顶面（位移）：t5_v1 同款 plane 写法
  L.push(`\t\tside\n\t\t{\n\t\t\t"id" "${id()}"\n\t\t\t"plane" "(${X0} ${Y0} ${ZTOP}) (${X1} ${Y1} ${ZTOP}) (${X1} ${Y0} ${ZTOP})"\n\t\t\t"material" "${MAT}"\n\t\t\t"uaxis" "[1 0 0 0] 0.25"\n\t\t\t"vaxis" "[0 -1 0 0] 0.25"\n\t\t\t"rotation" "0"\n\t\t\t"lightmapscale" "16"\n\t\t\t"smoothing_groups" "0"\n${dispExtra}\n\t\t}`);
  return L.join("\n");
}

let _id = 1;
const id = () => String(_id++);

// 生成 dispinfo 文本；opts 控制各块
function dispinfo(opt = {}) {
  const power = opt.power ?? 3;
  const n = (1 << power) + 1;
  const h = opt.h ?? H; // 9x9 高度表
  const oh = (r, c) => (h[r] && h[r][c]) || 0;
  const L = ["\t\t\tdispinfo", "\t\t\t{"];
  L.push(`\t\t\t\t"power" "${power}"`);
  L.push(`\t\t\t\t"startposition" "[${X0} ${Y0} ${ZTOP}]"`);
  L.push('\t\t\t\t"flags" "0"');
  L.push('\t\t\t\t"elevation" "0"');
  L.push('\t\t\t\t"subdiv" "0"');
  const rows = (label, vals, count) => {
    L.push(`\t\t\t\t${label}`, "\t\t\t\t{");
    for (let r = 0; r < (opt.rows ?? n); r++) L.push(`\t\t\t\t\t"row${r}" "${vals(r)}"`);
    L.push("\t\t\t\t}");
  };
  // 正常量：位移方向
  rows("normals", (r) => Array.from({ length: n }, (_, c) => oh(r, c) > 0 ? "0 0 1" : "0 0 1").join(" "));
  if (opt.distMode !== "offset") {
    rows("distances", (r) => Array.from({ length: n }, (_, c) => String(oh(r, c))).join(" "), n);
  } else {
    rows("distances", () => Array(n).fill("1").join(" "), n);
  }
  if (opt.distMode === "offset") {
    rows("offsets", (r) => Array.from({ length: n }, (_, c) => `0 0 ${oh(r, c)}`).join(" "), n);
  } else {
    rows("offsets", () => Array.from({ length: n }, () => "0 0 0").join(" "), n);
  }
  if (!opt.noOffsetNormals) rows("offset_normals", () => Array.from({ length: n }, () => "0 0 1").join(" "), n);
  if (!opt.noAlphas) rows("alphas", () => Array.from({ length: n }, () => "0").join(" "), n);
  const tagRows = opt.tagRows ?? (1 << power);
  const tagCols = opt.tagCols ?? (1 << (power + 1));
  L.push("\t\t\t\ttriangle_tags", "\t\t\t\t{");
  for (let r = 0; r < tagRows; r++) L.push(`\t\t\t\t\t"row${r}" "${Array(tagCols).fill("9").join(" ")}"`);
  L.push("\t\t\t\t}");
  L.push('\t\t\t\tallowed_verts', "\t\t\t\t{", '\t\t\t\t\t"10" "-1 -1 -1 -1 -1 -1 -1 -1 -1 -1"', "\t\t\t\t}");
  L.push("\t\t\t}");
  return L.join("\n");
}

function vmf(dispBlock) {
  return `versioninfo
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
	solid
	{
		"id" "2"
${sides(dispBlock)}
		editor
		{
			"color" "0 180 0"
			"visgroupshown" "1"
			"visgroupautoshown" "1"
			"logicalpos" "[0 0]"
		}
	}
}
cameras
{
}
cordon
{
	"active" "0"
}
`;
}

// 变体：名称 → dispinfo 选项
const variants = {
  // 完全对齐 SDK 参考（power3：9 行、triangle_tags 8x16、offset_normals+alphas）
  A_full_ref: {},
  // 当前 dispSolid 的写法：triangle_tags 7x7
  B_tags_7x7: { tagRows: 7, tagCols: 7 },
  // 缺 offset_normals + alphas（当前 dispSolid）
  C_missing_blocks: { noOffsetNormals: true, noAlphas: true },
  D_only_missing_alphas: { noAlphas: true },
  E_only_missing_offsetnormals: { noOffsetNormals: true },
  // 高度放 offsets、distances=1（当前 dispSolid 的做法）
  F_heights_in_offsets: { distMode: "offset" },
};

const only = process.argv[2];
const results = [];
for (const [name, opt] of Object.entries(variants)) {
  if (only && name !== only) continue;
  const vmfPath = path.join(OUT, `t_${name}.vmf`);
  fs.writeFileSync(vmfPath, vmf(dispinfo(opt)));
  // 清掉旧 mdmp
  for (const f of fs.readdirSync(OUT)) if (f.endsWith(".mdmp")) fs.rmSync(path.join(OUT, f));
  const t0 = Date.now();
  let out = "", code = 0, crashed = false;
  try {
    out = execFileSync(VBSP, ["-game", L4D2, vmfPath], { encoding: "utf8", timeout: 120000, cwd: OUT, windowsHide: true });
  } catch (e) {
    code = e.status ?? -1;
    out = String(e.stdout || "") + String(e.stderr || "");
    crashed = true;
  }
  const dumps = fs.readdirSync(OUT).filter((f) => f.endsWith(".mdmp"));
  const bsp = vmfPath.replace(/\.vmf$/i, ".bsp");
  const okBsp = fs.existsSync(bsp);
  const tail = out.trim().split(/\r?\n/).slice(-6).join(" | ");
  results.push({ name, exit: code, crashed, dumps: dumps.length, bsp: okBsp, ms: Date.now() - t0, tail });
  console.log(`[${name}] exit=${code} crashed=${crashed} mdmp=${dumps.length} bsp=${okBsp} ${Date.now() - t0}ms`);
  console.log(`    ${tail}`);
}
console.log("\n== 汇总 ==");
for (const r of results) console.log(`${r.name.padEnd(26)} exit=${String(r.exit).padStart(4)} bsp=${r.bsp ? "Y" : "N"} mdmp=${r.dumps} ${r.tail.slice(0, 90)}`);
fs.writeFileSync(path.join(OUT, "results.json"), JSON.stringify(results, null, 1));
