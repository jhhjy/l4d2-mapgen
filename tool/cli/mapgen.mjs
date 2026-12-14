#!/usr/bin/env node
// tool/cli/mapgen.mjs —— 生成器唯一命令入口（R526 确定性契约）
//
// 用法（全部离线，不联网、不编译、不起游戏）：
//   node tool/cli/mapgen.mjs gen  --spec schema/examples/small.json [--seed 覆盖] [--out 覆盖]
//   node tool/cli/mapgen.mjs verify-golden            # 复算 golden 三组，比对 sha256
//   node tool/cli/mapgen.mjs hash  --vmf <path>       # 单文件哈希
//
// 契约要点（docs/contract.md 第 2 组）：
//   输出固定为「一个 .vmf + 一个 <name>.gen.json」；<name>.gen.json 里记录 sha256/字节/面数，
//   同 spec 同 seed 必须得到同一个 sha256；不一致即视为破坏契约，命令返回非 0。

import { readFileSync, writeFileSync, mkdirSync, existsSync, statSync, readdirSync } from "node:fs";
import { createHash } from "node:crypto";
import { spawnSync } from "node:child_process";
import { dirname, join, resolve, basename } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));        // tool/cli
const REPO = resolve(HERE, "..", "..");                       // 仓库根
const GEN = join(REPO, "tool", "coord2map.mjs");              // 唯一正本（TOOL_VERSION 记录其 sha）
const GOLDEN_DIR = join(REPO, "golden");

/** 计算文件 sha256；文件不存在返回 null（不抛错，便于调用方判空） */
function sha256Of(path) {
  if (!existsSync(path)) return null;
  return createHash("sha256").update(readFileSync(path)).digest("hex");
}

/** 读 spec；缺失必填字段直接失败（不做静默兜底，避免产生"看似成功"的图） */
function loadSpec(p) {
  const spec = JSON.parse(readFileSync(p, "utf8"));
  if (spec.seed === undefined) throw new Error("spec 缺 seed：确定性契约要求 seed 必填");
  if (!spec.geometry) throw new Error("spec 缺 geometry（center+radiusM / bbox / polygon 三选一）");
  return spec;
}

/** 把 spec 翻译成 coord2map 的 argv —— 只暴露离线安全参数，编译/联网开关一律不带 */
function buildArgv(spec, seedOverride, outOverride) {
  const argv = [];
  const g = spec.geometry;
  if (g.center && g.radiusM) {
    argv.push("--center", g.center.join(","), "--radius", String(g.radiusM));
  } else if (g.bbox) {
    argv.push("--bbox", g.bbox.join(","));
  } else if (g.polygon) {
    argv.push("--polygon", g.polygon.map((p) => p.join(",")).join(";"));
  } else {
    throw new Error("geometry 三种形式一个都没有");
  }
  const seed = seedOverride !== undefined ? seedOverride : spec.seed;
  argv.push("--seed", String(seed));
  argv.push("--name", spec.name || "gen");
  const out = outOverride || spec.out || join(REPO, "maps", `${spec.name || "gen"}.vmf`);
  argv.push("--out", out);
  // 离线硬开关：不抓 OSM、地形走程序化，避免网络成败改变几何（B3/B4 阻断点）
  argv.push("--no-osm");
  // 【裁定11 定案】spec 里的 "proc" 必须映射成生成器真正认的 "random"：
  // 旧写法把 "proc" 原样当 --terrain-source 传下去，生成器不认这个值 → 落到 OSM 城市，
  // 实测同一 seed/半径铺装占比 51.53%（vs 正确随机地形 21.83%），差 2.4 倍就是这么来的。
  const _tsrc = spec.terrain === "dem" || spec.terrain === "proc" ? "random" : (spec.terrain || "random");
  argv.push("--terrain-source", _tsrc);
  // 图型开关按 spec 透传（只允许白名单，防止 spec 里塞进 --compile 之类）
  for (const flag of ["--island", "--wheat", "--highrise", "--metro", "--maze", "--bridge", "--cruise", "--skyisle"]) {
    if (spec.flags && spec.flags.includes(flag.replace(/^--/, ""))) argv.push(flag);
  }
  if (spec.weather) argv.push("--weather", String(spec.weather));
  // 【R528 裁定10-B④】地形构造白名单透传：disp = 位移面（官方做法），wedges = 楔形铺砖
  if (spec.terrainMode === "disp" || spec.terrainMode === "wedges") argv.push("--terrain-mode", spec.terrainMode);
  if (spec.timeOfDay) argv.push("--time-of-day", String(spec.timeOfDay));
  // 流隔离自检开关：置 MAPGEN_SELFTEST=1 时额外消费一条"新流"，产物 sha 不允许变化
  if (process.env.MAPGEN_SELFTEST === "1") argv.push("--selftest-stream");
  return { argv, out };
}

/** 统计 VMF 的 solid/entity 数：用于"产物是否被生成"的最低断言 */
function vmfStats(path) {
  const text = readFileSync(path, "utf8");
  const solid = (text.match(/\bsolid\b\s*\{/g) || []).length;
  const entity = (text.match(/\bentity\b\s*\{/g) || []).length;
  const skyname = (text.match(/"skyname"\s+"([^"]+)"/) || [])[1] || "";
  return { solid, entity, skyname };
}

/** gen 子命令：跑一次，落 .vmf + .gen.json，返回结果对象 */
function cmdGen(argv) {
  const opts = parseOpts(argv);
  if (!opts.spec) throw new Error("gen 需要 --spec <path>");
  const spec = loadSpec(resolve(opts.spec));
  const { argv: genArgv, out } = buildArgv(
    spec,
    opts.seed !== undefined ? Number(opts.seed) : undefined,
    opts.out
  );
  mkdirSync(dirname(out), { recursive: true });
  const t0 = Date.now();
  const r = spawnSync(process.execPath, [GEN, ...genArgv], { cwd: REPO, encoding: "utf8" });
  const ms = Date.now() - t0;
  const sha = sha256Of(out);
  if (!sha) throw new Error(`生成失败，未落盘：${out}\n${(r.stderr || "").slice(-800)}`);
  const st = statSync(out);
  const stats = vmfStats(out);
  // 【R528 裁定5】把生成器写的门权威字段（.gen.stats.json）并进 .gen.json，作为唯一可信源
  let sidecar = null;
  try {
    const sp = out.replace(/\.vmf$/i, ".gen.stats.json");
    if (existsSync(sp)) sidecar = JSON.parse(readFileSync(sp, "utf8"));
  } catch { sidecar = null; }
  const rec = {
    spec: basename(opts.spec),
    name: spec.name,
    seed: opts.seed !== undefined ? Number(opts.seed) : spec.seed,
    vmf: out,
    sha256: sha,
    bytes: st.size,
    solids: stats.solid,
    entities: stats.entity,
    skyname: stats.skyname,
    gen_ms: ms,
    tool_sha256: sha256Of(GEN),
    at: new Date().toISOString(),
    // 门：权威值来自生成器自身；qprobe 仅交叉校验
    door: sidecar ? {
      clear_width_u: sidecar.doorClearWidth,
      count: sidecar.doorCount,
      origin: sidecar.doorOrigin,
      angles: sidecar.doorAngles,
      source: "generator",
    } : { source: "missing" },
  };
  const recPath = out.replace(/\.vmf$/i, ".gen.json");
  writeFileSync(recPath, JSON.stringify(rec, null, 2), "utf8");
  console.log(`GEN ${spec.name} seed=${rec.seed} sha=${sha.slice(0, 16)} bytes=${rec.bytes} solids=${rec.solids} ents=${rec.entities} ${ms}ms`);
  console.log(`REC ${recPath}`);
  return rec;
}

/** verify-golden：按 golden/*.json 依次复算，逐条给 MATCH/MISMATCH
 *  注意：VMF 里会写入输出路径，所以基线必须用与校验收敛的固定输出名（_golden_<name>.vmf），
 *  否则"同图不同路径"会被误判为不确定。MAPGEN_GOLDEN_RECORD=1 时改为记录基线。
 */
function cmdVerifyGolden() {
  if (!existsSync(GOLDEN_DIR)) throw new Error("缺 golden/ 目录");
  const specs = readdirSync(GOLDEN_DIR).filter((f) => f.endsWith(".json") && !f.endsWith(".gen.json"));
  if (!specs.length) throw new Error("golden/ 下没有基线文件");
  const record = process.env.MAPGEN_GOLDEN_RECORD === "1";
  let bad = 0;
  for (const f of specs) {
    const file = join(GOLDEN_DIR, f);
    const base = JSON.parse(readFileSync(file, "utf8"));
    const name = base.name || f.replace(/\.json$/, "");
    const rec = cmdGen(["--spec", join(GOLDEN_DIR, base.specFile), "--out", join(REPO, "maps", `_golden_${name}.vmf`)]);
    if (record) {
      base.sha256 = rec.sha256;
      base.bytes = rec.bytes;
      base.solids = rec.solids;
      base.recorded_at = new Date().toISOString();
      writeFileSync(file, JSON.stringify(base, null, 2), "utf8");
      console.log(`RECORD ${name} sha=${rec.sha256.slice(0, 16)}`);
      continue;
    }
    // 基线允许存 16 位短哈希（便于人读）：短于 64 位时按前缀比对
    const exp = String(base.sha256 || "");
    const ok = exp.length >= 64 ? rec.sha256 === exp : rec.sha256.startsWith(exp) && exp.length >= 8;
    if (!ok) bad++;
    console.log(`${ok ? "MATCH" : "MISMATCH"} ${name} expect=${String(base.sha256).slice(0, 16)} got=${rec.sha256.slice(0, 16)}`);
  }
  if (record) { console.log("GOLDEN RECORDED"); return; }
  if (bad) { console.error(`GOLDEN FAIL ${bad}/${specs.length}`); process.exit(1); }
  console.log(`GOLDEN PASS ${specs.length}/${specs.length}`);
}

/** 极简参数解析：只认 --k v 与 --k=v 两种写法 */
function parseOpts(argv) {
  const o = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith("--")) continue;
    const k = a.slice(2);
    const eq = k.indexOf("=");
    if (eq >= 0) { o[k.slice(0, eq)] = k.slice(eq + 1); continue; }
    const next = argv[i + 1];
    if (next === undefined || next.startsWith("--")) { o[k] = true; } else { o[k] = next; i++; }
  }
  return o;
}

const [cmd, ...rest] = process.argv.slice(2);
try {
  if (cmd === "gen") cmdGen(rest);
  else if (cmd === "verify-golden") cmdVerifyGolden();
  else if (cmd === "hash") {
    const p = parseOpts(rest).vmf;
    const s = sha256Of(resolve(String(p)));
    if (!s) throw new Error(`文件不存在：${p}`);
    console.log(s);
  } else {
    console.log("mapgen: gen | verify-golden | hash");
    process.exit(2);
  }
} catch (e) {
  console.error("ERR " + e.message);
  process.exit(1);
}
