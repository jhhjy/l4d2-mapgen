// tool/fix-addon-mission.mjs —— 第21批：给已生成的 addon VPK 补 missions/<name>.txt
// 直接调用游戏自带 vpk.exe 的 "a"（追加文件）命令，不解包/重打包，最大程度保留原 VPK 内容。
//
// 用法：
//   node tool/fix-addon-mission.mjs --vpk <文件>
//   node tool/fix-addon-mission.mjs --all            # 游戏 addons/ + maps/ 下所有本工具产出的 VPK
//   node tool/fix-addon-mission.mjs --all --dry
import { readFileSync, writeFileSync, mkdirSync, existsSync, readdirSync, copyFileSync, statSync, rmSync } from "node:fs";
import { join, basename, resolve } from "node:path";
import { execFileSync } from "node:child_process";
import { listVpk } from "./lib/vpk.mjs";

const args = process.argv.slice(2);
const getArg = (n, d) => { const i = args.indexOf("--" + n); return i >= 0 && args[i + 1] ? args[i + 1] : d; };
const GAME = getArg("game", "D:/SteamLibrary/steamapps/common/Left 4 Dead 2");
const gameDir = join(GAME, "left4dead2");
const addonsDir = join(gameDir, "addons");
const mapsDir = resolve("maps");
const backupDir = join(mapsDir, "_vpk-backup");
const patchedDir = join(mapsDir, "_patched");
const stageRoot = join(mapsDir, "_mission_stage");
const vpkExe = join(GAME, "bin", "vpk.exe");
const dry = args.includes("--dry");
const stamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);

function missionText(name) {
  return [
    '"mission"',
    "{",
    `\t"Name"\t\t"${name.replace(/[^A-Za-z0-9]/g, "")}"`,
    '\t"Version"\t"1"',
    '\t"Author"\t"coord2map"',
    '\t"Website"\t""',
    `\t"DisplayTitle"\t"${name}"`,
    '\t"Description"\t"真实经纬度自动生成地图"',
    `\t"Image"\t\t"maps/${name}"`,
    "",
    '\t"modes"',
    "\t{",
    '\t\t"coop"',
    "\t\t{",
    '\t\t\t"1"',
    "\t\t\t{",
    `\t\t\t\t"Map"\t\t"${name}"`,
    `\t\t\t\t"DisplayName"\t"${name}"`,
    `\t\t\t\t"Image"\t\t"maps/${name}"`,
    "\t\t\t}",
    "\t\t}",
    "\t}",
    "}",
    "",
  ].join("\r\n");
}

function addMission(vpkPath, name) {
  const dir = join(stageRoot, name);
  rmSync(dir, { recursive: true, force: true });
  mkdirSync(join(dir, "missions"), { recursive: true });
  writeFileSync(join(dir, "missions", `${name}.txt`), missionText(name), "utf8");
  if (dry) {
    console.log(`  [dry] 会往 ${vpkPath} 追加 missions/${name}.txt`);
    return "dry";
  }
  const tmpVpk = join(dir, `${name}.vpk`);
  copyFileSync(vpkPath, tmpVpk);
  const rel = join("missions", `${name}.txt`);
  execFileSync(vpkExe, ["a", tmpVpk, rel], { stdio: "pipe", timeout: 180000, cwd: dir });
  const out = execFileSync(vpkExe, ["l", tmpVpk], { encoding: "utf8", timeout: 60000 });
  if (!out.toLowerCase().includes(`missions/${name}.txt`.toLowerCase())) throw new Error("追加后 vpk 列表里没有 missions 文件");
  return tmpVpk;
}

function isOurs(vpkPath) {
  try {
    const { files } = listVpk(vpkPath);
    return files.some((f) => /^maps\/.*\.bsp$/i.test(f)) || files.some((f) => f.toLowerCase() === "addoninfo.txt");
  } catch { return false; }
}

function patchTarget(vpkPath) {
  const name = basename(vpkPath).replace(/\.vpk$/i, "");
  console.log(`\n=== ${vpkPath}`);
  const tmp = addMission(vpkPath, name);
  if (tmp === "dry") return true;
  try {
    mkdirSync(backupDir, { recursive: true });
    const bak = join(backupDir, `${name}-${stamp}.vpk`);
    copyFileSync(vpkPath, bak);
    copyFileSync(tmp, vpkPath);
    console.log(`  ✅ 已补 missions/${name}.txt（${Math.round(statSync(vpkPath).size / 1024)} KB；原包备份 ${bak}）`);
    return true;
  } catch (e) {
    mkdirSync(patchedDir, { recursive: true });
    const out = join(patchedDir, `${name}.vpk`);
    copyFileSync(tmp, out);
    console.log(`  ⚠ 原 VPK 被占用（${e.code || e.message}）→ 已输出补丁包：${out}`);
    console.log("     关闭 L4D2 后运行 tool/install-campaign-vpks.ps1 替换进 addons（会先备份原包）");
    return "patched";
  }
}

const targets = [];
if (args.includes("--all")) {
  const seen = new Set();
  for (const dir of [addonsDir, mapsDir]) {
    if (!existsSync(dir)) continue;
    for (const f of readdirSync(dir)) {
      if (!/\.vpk$/i.test(f)) continue;
      if (/^_vpk_stage|_repack|_stage_|_testaddon/i.test(f)) continue;
      const nm = f.toLowerCase();
      if (seen.has(nm)) continue;
      const p = join(dir, f);
      if (!isOurs(p)) continue;
      seen.add(nm);
      targets.push(p);
    }
  }
} else {
  const vpk = getArg("vpk", "");
  if (!vpk) { console.error("用法：--vpk <文件> 或 --all"); process.exit(2); }
  targets.push(resolve(vpk));
}
console.log(`目标 ${targets.length} 个 VPK${dry ? "（dry）" : ""}`);
let ok = 0, fail = 0;
for (const t of targets) {
  try { patchTarget(t); ok++; } catch (e) { fail++; console.error(`  ❌ ${t}: ${e.message}`); }
}
console.log(`\n完成：成功 ${ok} / 失败 ${fail}`);
if (fail) process.exit(1);

