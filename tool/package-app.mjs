// tool/package-app.mjs —— 把"程序 + 工具脚本 + 素材"打成一个自包含目录（并压成 zip）
//
// 产物：dist/地图生成器-demo-<日期>/
//   ├─ 地图生成器-demo.exe  （Demo 主程序）
//   ├─ 启动.bat             （双击即用，自动用本目录做工作区）
//   ├─ tool/                （生成管线：coord2map、贴图、预览…）
//   │   ├─ generated/materials/  ← 程序化生成的中式贴图/积雪贴图（素材）
//   │   └─ lib/
//   └─ README-现实坐标建图.md
//
// 用法: node tool/package-app.mjs [--no-zip]
import fs, { cpSync, existsSync, mkdirSync, rmSync, writeFileSync, readdirSync, statSync } from "node:fs";
import { join, resolve } from "node:path";
import { execFileSync } from "node:child_process";

const ROOT = resolve(".");
const stamp = new Date().toISOString().slice(0, 10).replace(/-/g, "");
const OUT = join(ROOT, "dist", `地图生成器-demo-${stamp}`);
const EXE = "地图生成器-demo.exe";

if (existsSync(OUT)) rmSync(OUT, { recursive: true, force: true });
mkdirSync(OUT, { recursive: true });

const must = (p, label) => {
  if (!existsSync(p)) { console.log(`⚠ 缺少 ${label}：${p}`); return false; }
  return true;
};

// 1) 主程序
if (must(join(ROOT, EXE), "Demo 主程序")) cpSync(join(ROOT, EXE), join(OUT, EXE));

// 2) 工具管线（脚本 + 素材）
for (const item of ["coord2map.mjs", "gen-textures.mjs", "render-preview.ps1", "find-materials.mjs", "gen-basic-level.mjs", "official-stats.mjs", "official-details.mjs", "inspect-official.mjs",
                    "build_campaign.ps1", "build_maze_alone.ps1", "compile-fast.ps1", "make_maze_alone.py"]) {
  const src = join(ROOT, "tool", item);
  if (existsSync(src)) cpSync(src, join(OUT, "tool", item));
}
for (const dir of ["lib", "generated", "maze_vmf"]) {
  const src = join(ROOT, "tool", dir);
  if (existsSync(src)) cpSync(src, join(OUT, "tool", dir), { recursive: true });
}
if (existsSync(join(ROOT, "tool", "app.ico"))) cpSync(join(ROOT, "tool", "app.ico"), join(OUT, "tool", "app.ico"));
if (existsSync(join(ROOT, "tool", "app.manifest"))) cpSync(join(ROOT, "tool", "app.manifest"), join(OUT, "tool", "app.manifest"));

// 3) 文档
for (const doc of readdirSync(ROOT).filter((f) => f.startsWith("README-"))) {
  cpSync(join(ROOT, doc), join(OUT, doc));
}

// 3.2) 海岛 c3 的可加载定稿（Demo 生成 c3 时直接复用，避免 brush model *4 崩溃）
const repairC3 = join(ROOT, "maps", "campaign", "island_c3_spawnfinal.vmf");
if (existsSync(repairC3)) {
  mkdirSync(join(OUT, "maps", "campaign"), { recursive: true });
  cpSync(repairC3, join(OUT, "maps", "campaign", "island_c3_spawnfinal.vmf"));
}

// 3.5) 随包携带 Node 运行时（零依赖）
try {
  const nodeExe = process.execPath;
  if (nodeExe && fs.existsSync(nodeExe)) {
    mkdirSync(join(OUT, "runtime"), { recursive: true });
    cpSync(nodeExe, join(OUT, "runtime", "node.exe"));
    console.log("已打包 Node 运行时：", nodeExe);
  }
} catch (e) { console.log("⚠ 打包 Node 失败：", e.message); }

// 4) 启动器（把当前目录当工作区）
writeFileSync(join(OUT, "启动.bat"),
  "@echo off\r\n" +
  "cd /d \"%~dp0\"\r\n" +
  "start \"\" \"%~dp0" + EXE + "\"\r\n", "utf8");

// 统计体积
function dirSize(p) {
  let s = 0;
  for (const f of readdirSync(p)) {
    const fp = join(p, f);
    const st = statSync(fp);
    s += st.isDirectory() ? dirSize(fp) : st.size;
  }
  return s;
}
const mb = (n) => (n / 1024 / 1024).toFixed(1);
console.log(`📦 已打包目录：${OUT}（${mb(dirSize(OUT))} MB）`);

// 5) 压 zip
if (!process.argv.includes("--no-zip")) {
  const zip = OUT + ".zip";
  try {
    execFileSync("powershell", ["-NoProfile", "-Command", `Compress-Archive -Path '${OUT}' -DestinationPath '${zip}' -Force`], { stdio: "ignore" });
    console.log(`🗜 已压缩：${zip}（${mb(statSync(zip).size)} MB）`);
  } catch (e) {
    console.log("⚠ 压缩失败（目录已生成，可手动压缩）：", e.message);
  }
}

