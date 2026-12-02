// tool/repack-addon.mjs —— 把新 bsp 塞进现有 addon VPK（第22批：xian_8548 门朝向修复后回写）
// 做法：解包全部条目 → 覆盖 maps/<name>.bsp → vpk.exe 重打包 → 备份原包后替换
import { readFileSync, writeFileSync, mkdirSync, existsSync, readdirSync, copyFileSync, rmSync, statSync } from "node:fs";
import { join, basename, dirname } from "node:path";
import { execFileSync } from "node:child_process";
import { listVpk } from "./lib/vpk.mjs";

const args = process.argv.slice(2);
const getArg = (n, d) => { const i = args.indexOf("--" + n); return i >= 0 && args[i + 1] ? args[i + 1] : d; };
const vpkPath = getArg("vpk", "");
const bspNew = getArg("bsp", "");
const game = getArg("game", "D:/SteamLibrary/steamapps/common/Left 4 Dead 2");
if (!vpkPath || !bspNew) { console.error("用法：--vpk <addon.vpk> --bsp <新 bsp>"); process.exit(2); }
const name = basename(vpkPath).replace(/\.vpk$/i, "");
const vpkExe = join(game, "bin", "vpk.exe");
const stage = join("maps", "_rebuild", name);
const backupDir = join("maps", "_vpk-backup");
const stamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);

// 解包
const { entries, version, treeSize } = listVpk(vpkPath);
const dirBuf = readFileSync(vpkPath);
const base = basename(vpkPath).replace(/_dir\.vpk$/i, "").replace(/\.vpk$/i, "");
const dataStart = (version === 2 ? 28 : 12) + treeSize;
const rel = entries.some((e) => e.archiveIndex === 0x7fff && e.length > 0 && e.offset < dataStart);
const volCache = new Map();
const readVol = (idx) => { const p = join(dirname(vpkPath), `${base}_${String(idx).padStart(3, "0")}.vpk`); if (!volCache.has(p)) volCache.set(p, readFileSync(p)); return volCache.get(p); };
rmSync(stage, { recursive: true, force: true });
mkdirSync(stage, { recursive: true });
for (const e of entries) {
  const parts = [];
  if (e.preloadBytes > 0) parts.push(dirBuf.subarray(e.preloadOffset, e.preloadOffset + e.preloadBytes));
  if (e.length > 0) {
    const off = e.archiveIndex === 0x7fff && rel ? dataStart + e.offset : e.offset;
    const buf = e.archiveIndex === 0x7fff ? dirBuf : readVol(e.archiveIndex);
    parts.push(buf.subarray(off, off + e.length));
  }
  const out = join(stage, e.path);
  mkdirSync(dirname(out), { recursive: true });
  writeFileSync(out, Buffer.concat(parts));
}
// 覆盖 bsp
const bspRel = `maps/${name}.bsp`;
mkdirSync(join(stage, "maps"), { recursive: true });
copyFileSync(bspNew, join(stage, bspRel));
// 确保 missions
if (!existsSync(join(stage, "missions", `${name}.txt`))) {
  console.error("⚠ 现有 VPK 里没有 missions 文件，请先跑 fix-addon-mission.mjs");
  process.exit(1);
}
// 重打包
const produced = `${stage}.vpk`;
try { rmSync(produced, { force: true }); } catch {}
execFileSync(vpkExe, [stage], { stdio: "pipe", timeout: 300000, cwd: dirname(stage) });
if (!existsSync(produced)) throw new Error("vpk.exe 未产出 vpk");
// 备份 + 替换
mkdirSync(backupDir, { recursive: true });
const bak = join(backupDir, `${name}-${stamp}.vpk`);
copyFileSync(vpkPath, bak);
try {
  copyFileSync(produced, vpkPath);
  console.log(`✅ ${vpkPath} 已更新（${Math.round(statSync(vpkPath).size / 1024)} KB，备份 ${bak}）`);
} catch (e) {
  const patched = join("maps", "_patched");
  mkdirSync(patched, { recursive: true });
  copyFileSync(produced, join(patched, `${name}.vpk`));
  console.log(`⚠ 原包被占用（${e.code || e.message}），补丁包：maps/_patched/${name}.vpk`);
}
