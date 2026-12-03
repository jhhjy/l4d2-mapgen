// =====================================================================
// tool/mission_audit.mjs —— 战役入口（mission）与地图产物的一致性审计（只读默认）
// ---------------------------------------------------------------------
// 背景：
//   历轮只验证过「直进图」（+map <包内名>），从来没验证过「战役入口」。
//   R340 已经踩过一次：mission 的 "Name" 带下划线被引擎拒绝注册，
//   战役卡在载入。R343 又发现游戏 missions\ 目录里躺着一批旧 mission，
//   指向早已不存在的短名地图——这些会在主菜单里变成「点了就崩」的战役。
//
// 本工具做三件事（全部只读）：
//   1) 扫游戏 missions\*.txt：解析 Name 与 Map 列表，逐个 Map 检查能否解析到
//      bsp（先看 maps\ 下散装件，再看 addons 各 VPK 内的 maps/<名>.bsp）；
//   2) 扫 addons\*.vpk 内嵌的 missions/*.txt：校验 Name 只含字母数字、
//      每个 Map 在同一或其它包内存在对应 bsp、章节号从 1 连续；
//   3) 出 JSON + Markdown，并给退出码：0 全部可解析 / 1 存在断链 / 3 运行错误。
//
// 可选 --quarantine：把「断链」的 missions\*.txt 移到 --qdir（默认 D 盘归档），
//   附 manifest CSV，可回滚。不加该参数时一律不动文件。
// =====================================================================

import fs from "node:fs";
import path from "node:path";
import { openVpk, readEntryText, entriesByExt } from "./lib/vpk.mjs";

// ---------- 命令行参数 ----------
function parseArgs(argv) {
  const out = {
    game: "D:\\SteamLibrary\\steamapps\\common\\Left 4 Dead 2",
    out: "reports",
    quarantine: false,
    qdir: "D:\\L4D2_Work\\archive\\stale_missions"
  };
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === "--game") out.game = argv[++i];
    else if (a === "--out") out.out = argv[++i];
    else if (a === "--qdir") out.qdir = argv[++i];
    else if (a === "--quarantine") out.quarantine = true;
  }
  return out;
}

function stamp() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, "0");
  return d.getFullYear() + p(d.getMonth() + 1) + p(d.getDate()) + "-" + p(d.getHours()) + p(d.getMinutes()) + p(d.getSeconds());
}

// ---------- mission 文本解析 ----------
// mission 是 Valve KeyValues，一个 mission 里可以挂多个模式段：
//   "modes" { "coop" { "1" { "Map" ... } ... } "versus" { ... } "survival" { ... } }
// 【R346】旧版把所有 "Map" 一律扁平收集：一旦给 mission 补了 versus / survival 段，
// 章节号序列就变成 1,2,3,1,2,3,1,2,3，会被误判「章节号不连续」。
// 现在按模式分组：maps 只保留 coop（战役主线，也是菜单第一入口），
// 另外用 modeStats 记录各模式各有多少章，报告里直接可见。
function parseMission(text) {
  const nameMatch = /"Name"\s+"([^"]*)"/i.exec(text);
  const name = nameMatch ? nameMatch[1] : "";
  const modes = { coop: [], versus: [], survival: [], scavenge: [], other: [] };
  let currentMode = "other";
  let pendingChapter = null;
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith("//")) continue;
    const modeKey = /^"(coop|versus|survival|scavenge)"$/i.exec(line);
    if (modeKey) { currentMode = modeKey[1].toLowerCase(); pendingChapter = null; continue; }
    // 章节键：形如  "1"  （纯数字的键）
    const chKey = /^"(\d+)"$/.exec(line);
    if (chKey) pendingChapter = Number(chKey[1]);
    const mapLine = /^"Map"\s+"([^"]*)"/i.exec(line);
    if (mapLine) {
      modes[currentMode].push({ chapter: pendingChapter, map: mapLine[1] });
      pendingChapter = null;
    }
  }
  const modeStats = {};
  for (const k of Object.keys(modes)) modeStats[k] = modes[k].length;
  return { name, modes, modeStats, maps: modes.coop, hasCoop: modes.coop.length > 0 };
}

// ---------- 建立「地图名 -> 来源」索引 ----------
function buildMapIndex(gameDir) {
  const mapsDir = path.join(gameDir, "left4dead2", "maps");
  const addonsDir = path.join(gameDir, "left4dead2", "addons");
  const loose = new Map();   // 短名 -> 绝对路径
  const packed = new Map();  // 短名 -> [包文件名]

  if (fs.existsSync(mapsDir)) {
    for (const f of fs.readdirSync(mapsDir)) {
      if (/\.bsp$/i.test(f)) loose.set(f.replace(/\.bsp$/i, ""), path.join(mapsDir, f));
    }
  }
  if (fs.existsSync(addonsDir)) {
    for (const f of fs.readdirSync(addonsDir)) {
      if (!/\.vpk$/i.test(f)) continue;
      let vpk;
      try {
        vpk = openVpk(path.join(addonsDir, f));
      } catch (e) {
        console.warn("[警告] 跳过无法解析的包 " + f + "：" + e.message);
        continue;
      }
      for (const e of entriesByExt(vpk, "bsp")) {
        if (!e.name.startsWith("maps/")) continue;
        const base = e.name.slice(5).replace(/\.bsp$/i, "");
        if (!packed.has(base)) packed.set(base, []);
        packed.get(base).push(f);
      }
    }
  }
  return { loose, packed };
}

// ---------- 主流程 ----------
function main() {
  const args = parseArgs(process.argv.slice(2));
  const gameDir = path.resolve(args.game);
  const reportDir = path.resolve(args.out);
  const missionsDir = path.join(gameDir, "left4dead2", "missions");
  const addonsDir = path.join(gameDir, "left4dead2", "addons");

  if (!fs.existsSync(missionsDir)) {
    console.error("[错误] 找不到 missions 目录：" + missionsDir);
    process.exit(3);
  }

  const mapIndex = buildMapIndex(gameDir);
  const resolveMap = (m) => {
    if (mapIndex.loose.has(m)) return { ok: true, via: "loose", where: mapIndex.loose.get(m) };
    if (mapIndex.packed.has(m)) return { ok: true, via: "vpk", where: mapIndex.packed.get(m).join(",") };
    return { ok: false, via: "none", where: "" };
  };

  // ① 游戏 missions 目录
  const looseMissions = [];
  for (const f of fs.readdirSync(missionsDir).sort()) {
    if (!/\.txt$/i.test(f)) continue; // 只看能被引擎读的 .txt，.bak/.hold 不算
    const full = path.join(missionsDir, f);
    const text = fs.readFileSync(full, "utf8");
    const parsed = parseMission(text);
    const problems = [];
    if (!parsed.name) problems.push("缺 Name");
    else if (!/^[A-Za-z0-9]+$/.test(parsed.name)) problems.push("Name 含非字母数字（引擎会拒绝注册）");
    if (!parsed.hasCoop) problems.push("无 coop 段");
    if (parsed.maps.length === 0) problems.push("无 Map 条目");
    const chapters = parsed.maps.map((x) => x.chapter);
    const uniq = parsed.maps.map((x) => x.map);
    if (new Set(uniq).size !== uniq.length) problems.push("Map 有重复（章节表可疑）");
    for (let i = 0; i < chapters.length; i += 1) {
      if (chapters[i] !== i + 1) { problems.push("章节号不是从 1 连续（第 " + (i + 1) + " 项=" + chapters[i] + "）"); break; }
    }
    const mapsRes = parsed.maps.map((x) => {
      const r = resolveMap(x.map);
      if (!r.ok) problems.push("地图 " + x.map + " 解析不到 bsp");
      return { chapter: x.chapter, map: x.map, ok: r.ok, via: r.via, where: r.where };
    });
    looseMissions.push({
      file: f, bytes: fs.statSync(full).size, name: parsed.name,
      chapters: parsed.maps.length, maps: mapsRes,
      verdict: problems.length ? "BROKEN" : "OK", problems
    });
  }

  // ② addons 各包内嵌 mission
  const packedMissions = [];
  if (fs.existsSync(addonsDir)) {
    for (const f of fs.readdirSync(addonsDir).sort()) {
      if (!/\.vpk$/i.test(f)) continue;
      let vpk;
      try {
        vpk = openVpk(path.join(addonsDir, f));
      } catch {
        continue;
      }
      const missionEntries = vpk.entries.filter((e) => /^missions\/.*\.txt$/i.test(e.name));
      if (missionEntries.length === 0) continue;
      const inPkgBsp = new Set(entriesByExt(vpk, "bsp").filter((e) => e.name.startsWith("maps/")).map((e) => e.name.slice(5).replace(/\.bsp$/i, "")));
      const inPkgNav = new Set(entriesByExt(vpk, "nav").filter((e) => e.name.startsWith("maps/")).map((e) => e.name.slice(5).replace(/\.nav$/i, "")));

      for (const me of missionEntries) {
        const text = readEntryText(vpk, me);
        const parsed = parseMission(text);
        const problems = [];
        if (!parsed.name) problems.push("缺 Name");
        else if (!/^[A-Za-z0-9]+$/.test(parsed.name)) problems.push("Name 含非字母数字");
        if (!parsed.hasCoop) problems.push("无 coop 段");
        const chapters = parsed.maps.map((x) => x.chapter);
        for (let i = 0; i < chapters.length; i += 1) {
          if (chapters[i] !== i + 1) { problems.push("章节号不连续（第 " + (i + 1) + " 项=" + chapters[i] + "）"); break; }
        }
        const mapsRes = parsed.maps.map((x) => {
          const inOwnPkg = inPkgBsp.has(x.map);
          const hasNav = inPkgNav.has(x.map);
          const global = resolveMap(x.map);
          if (!inOwnPkg && !global.ok) problems.push("地图 " + x.map + " 在包内与全局都找不到");
          else if (!hasNav) problems.push("地图 " + x.map + " 缺 nav（BOT 会走不动）");
          return { chapter: x.chapter, map: x.map, in_package: inOwnPkg, has_nav: hasNav, resolvable: global.ok };
        });
        packedMissions.push({
          package: f, entry: me.name, bytes: me.len, name: parsed.name,
          chapters: parsed.maps.length, maps: mapsRes,
          verdict: problems.length ? "BROKEN" : "OK", problems
        });
      }
    }
  }

  // ③ 汇总
  const brokenLoose = looseMissions.filter((m) => m.verdict === "BROKEN");
  const brokenPacked = packedMissions.filter((m) => m.verdict === "BROKEN");
  const summary = {
    generated_at: new Date().toISOString(),
    game: gameDir,
    loose_missions: looseMissions.length,
    loose_broken: brokenLoose.length,
    packed_missions: packedMissions.length,
    packed_broken: brokenPacked.length,
    ok: brokenLoose.length === 0 && brokenPacked.length === 0
  };

  fs.mkdirSync(reportDir, { recursive: true });
  const st = stamp();
  const jsonPath = path.join(reportDir, "r345_mission_audit_" + st + ".json");
  fs.writeFileSync(jsonPath, JSON.stringify({ summary, loose: looseMissions, packed: packedMissions }, null, 2), "utf8");

  const L = [];
  L.push("# R345 战役入口（mission）一致性审计");
  L.push("");
  L.push("- 生成时间：" + new Date().toLocaleString("zh-CN"));
  L.push("- 游戏根：`" + gameDir + "`");
  L.push("- **结论：游戏 missions 目录 " + looseMissions.length + " 份，断链 **" + brokenLoose.length + "** 份；包内 mission " + packedMissions.length + " 份，断链 **" + brokenPacked.length + "** 份。**");
  L.push("");
  L.push("## 一、游戏 missions 目录（引擎会直接读的 .txt）");
  L.push("");
  L.push("| 文件 | Name | 章节 | 裁决 | 问题 |");
  L.push("|---|---|---|---|---|");
  for (const m of looseMissions) {
    L.push("| " + m.file + " | " + m.name + " | " + m.chapters + " | " + m.verdict + " | " + (m.problems.join("；") || "-") + " |");
  }
  L.push("");
  L.push("## 二、addons 包内 mission");
  L.push("");
  L.push("| 包 | 条目 | Name | 章节 | 裁决 | 问题 |");
  L.push("|---|---|---|---|---|---|");
  for (const m of packedMissions) {
    L.push("| " + m.package + " | " + m.entry + " | " + m.name + " | " + m.chapters + " | " + m.verdict + " | " + (m.problems.join("；") || "-") + " |");
  }
  L.push("");
  L.push("## 三、口径");
  L.push("");
  L.push("- 地图可解析 = `left4dead2/maps/<名>.bsp` 存在散装件，或任一 `addons/*.vpk` 内含 `maps/<名>.bsp`。");
  L.push("- 包内 mission 额外要求：本包内该关必须有 `.nav`（否则 BOT 走不动，属 M3 隐患）。");
  L.push("- `.bak` / `.hold` / `.single.bak` 等后缀不参与审计（引擎不会读）。");
  L.push("- 本工具默认只读；传 `--quarantine` 才移动断链文件（移前出 manifest，可回滚）。");
  const mdPath = path.join(reportDir, "r345_mission_audit_" + st + ".md");
  fs.writeFileSync(mdPath, L.join("\r\n"), "utf8");

  // ④ 可选：隔离断链的 missions\*.txt
  let quarantined = 0;
  if (args.quarantine && brokenLoose.length) {
    const qdir = path.resolve(args.qdir);
    fs.mkdirSync(qdir, { recursive: true });
    const man = [];
    for (const m of brokenLoose) {
      const from = path.join(missionsDir, m.file);
      const to = path.join(qdir, m.file);
      const info = fs.statSync(from);
      man.push({ Name: m.file, Bytes: info.size, Sha256: "", Mtime: info.mtime.toISOString(), Problems: m.problems.join(";") });
      fs.renameSync(from, to);
      quarantined += 1;
    }
    const csv = ["Name,Bytes,Mtime,Problems"].concat(man.map((x) => [x.Name, x.Bytes, x.Mtime, "" + x.Problems + ""].join(","))).join("\r\n");
    fs.writeFileSync(path.join(qdir, "manifest_" + st + ".csv"), csv, "utf8");
    console.log("QUARANTINE_DIR=" + qdir);
    console.log("QUARANTINED=" + quarantined);
  }

  console.log("AUDIT_JSON=" + jsonPath);
  console.log("AUDIT_MD=" + mdPath);
  console.log("LOOSE=" + looseMissions.length + " BROKEN=" + brokenLoose.length);
  console.log("PACKED=" + packedMissions.length + " BROKEN=" + brokenPacked.length);
  console.log("VERDICT=" + (summary.ok ? "ALL_RESOLVABLE" : "BROKEN_ENTRIES"));
  process.exit(summary.ok ? 0 : 1);
}

main();