#!/usr/bin/env node
// tool/space-audit.mjs —— 生成后空间自检 + 俯视概览图（PNG/SVG）
// 用法: node tool/space-audit.mjs maps/xian_8548.vmf xian_8548
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { deflateSync } from "node:zlib";

// 产物目录锚定到工作区根，而不是 process.cwd()。
// 否则在 tool\ 目录里运行时会写成 tool\maps\overviews\，与生成器的 maps\ 分家。
const TOOL_DIR = dirname(fileURLToPath(import.meta.url));
const WORKSPACE_ROOT = join(TOOL_DIR, "..");

const vmfPath = process.argv[2];
const name = process.argv[3] || "map";
const text = readFileSync(vmfPath, "utf8");
const lines = text.split(/\r?\n/);

function readBlock(start) {
  let d = 0, k = start;
  for (; k < lines.length; k++) {
    const t = lines[k];
    for (const ch of t) { if (ch === "{") d++; else if (ch === "}") d--; }
    if (k > start && d <= 0) break;
  }
  return { body: lines.slice(start + 1, k), end: k };
}

const solids = [];
for (let i = 0; i < lines.length; i++) {
  if (lines[i].trim() !== "solid") continue;
  const { body, end } = readBlock(i);
  i = end;
  const mats = [], pts = [];
  for (const t of body) {
    const mm = t.match(/"material"\s+"([^"]+)"/);
    if (mm) mats.push(mm[1]);
    const pm = t.match(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/);
    if (pm) pts.push([+pm[1], +pm[2], +pm[3]]);
  }
  if (pts.length < 4) continue;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]), zs = pts.map((p) => p[2]);
  const b = { x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys), z0: Math.min(...zs), z1: Math.max(...zs), mats };
  b.area = (b.x1 - b.x0) * (b.y1 - b.y0);
  b.h = b.z1 - b.z0;
  solids.push(b);
}

const entities = [];
for (let i = 0; i < lines.length; i++) {
  if (lines[i].trim() !== "entity") continue;
  const { body, end } = readBlock(i);
  i = end;
  const kv = {}; const epts = [];
  for (const t of body) {
    const m = t.match(/"([^"]+)"\s+"([^"]*)"/);
    if (m && m[1] !== "id" && m[1] !== "hammerid") kv[m[1]] = m[2];
    const pm = t.match(/\(([-\d.]+) ([-\d.]+) ([-\d.]+)\)/);
    if (pm) epts.push([+pm[1], +pm[2], +pm[3]]);
  }
  if (epts.length >= 4) {
    const xs = epts.map((p) => p[0]), ys = epts.map((p) => p[1]), zs = epts.map((p) => p[2]);
    kv._bbox = { x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys), z0: Math.min(...zs), z1: Math.max(...zs) };
  }
  if (kv.classname) entities.push(kv);

}

const isRoad = (s) => /asphalt|blacktop/i.test(s.mats.join(" ")) && s.h <= 120 && s.area > 500;
const isBuilding = (s) => /facade|brick|tile|glass|shopfront|metal_wall|concrete_ext/i.test(s.mats.join(" ")) && s.h > 120 && s.area > 3000;
const isStair = (s) => /sidewalk_tile/i.test(s.mats.join(" ")) && /facade_concrete/i.test(s.mats.join(" "));
const isWater = (s) => /liquid|water/i.test(s.mats.join(" "));

const roads = solids.filter(isRoad);
const pavement = solids.filter((s) => /asphalt|blacktop|blend_sidewalk|concrete_ext/i.test(s.mats.join(" ")) && s.h <= 120 && s.area > 300);
const stairs = solids.filter(isStair);
const waters = solids.filter(isWater);
let buildings = solids.filter(isBuilding);

// 合并相邻建筑 brush 为楼体簇
function mergeBoxes(list, pad = 24) {
  const used = new Array(list.length).fill(false);
  const out = [];
  for (let i = 0; i < list.length; i++) {
    if (used[i]) continue;
    let b = { ...list[i] }; used[i] = true; let changed = true;
    while (changed) {
      changed = false;
      for (let j = 0; j < list.length; j++) {
        if (used[j]) continue;
        const c = list[j];
        if (c.x0 <= b.x1 + pad && c.x1 >= b.x0 - pad && c.y0 <= b.y1 + pad && c.y1 >= b.y0 - pad) {
          b = { x0: Math.min(b.x0, c.x0), x1: Math.max(b.x1, c.x1), y0: Math.min(b.y0, c.y0), y1: Math.max(b.y1, c.y1), z0: Math.min(b.z0, c.z0), z1: Math.max(b.z1, c.z1), mats: [] };
          used[j] = true; changed = true;
        }
      }
    }
    out.push(b);
  }
  return out;
}
const buildingClusters = mergeBoxes(buildings, 32).sort((a, b) => b.area - a.area).slice(0, 80);
buildings = mergeBoxes(buildingClusters, 8);

const doors = entities.filter((e) => e.classname === "func_door" || e.classname === "prop_door_rotating" || e.classname === "func_door_rotating");
const lamps = entities.filter((e) => e.classname === "prop_static" && /streetlight|lamp|lightpole/i.test(e.model || ""));
const player = entities.find((e) => e.classname === "info_player_start");
function originOf(e) { const m = (e.origin || "").match(/([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)/); if (m) return [+m[1], +m[2], +m[3]]; if (e._bbox) return [(e._bbox.x0+e._bbox.x1)/2,(e._bbox.y0+e._bbox.y1)/2,(e._bbox.z0+e._bbox.z1)/2]; return null; }
function yawOf(e) { const m = (e.angles || "").match(/[-\d.]+\s+([-\d.]+)/); return m ? ((+m[1]) % 360 + 360) % 360 : 0; }
const doorRecs = doors.map((d) => ({ ...d, p: originOf(d), yaw: yawOf(d) })).filter((d) => d.p);
const verticalEnts = entities.filter((e) => /func_elevator|func_simpleladder|func_ladder/.test(e.classname || "")).map((e) => originOf(e)).filter(Boolean);
const interiorEnts = entities.filter((e) => /props_interiors|light/.test((e.model || "") + " " + (e.classname || ""))).map((e) => originOf(e)).filter(Boolean);
const safeSpots = entities.filter((e) => /info_landmark|info_player_start/.test(e.classname || "")).map((e) => originOf(e)).filter(Boolean);
const isSafehouse = (b) => safeSpots.some((p) => p[0] >= b.x0 - 600 && p[0] <= b.x1 + 600 && p[1] >= b.y0 - 600 && p[1] <= b.y1 + 600);
const isEnterable = (b) => doorRecs.some((d) => d.p[0] >= b.x0 - 250 && d.p[0] <= b.x1 + 250 && d.p[1] >= b.y0 - 250 && d.p[1] <= b.y1 + 250) || interiorEnts.some((p) => p[0] >= b.x0 && p[0] <= b.x1 && p[1] >= b.y0 && p[1] <= b.y1);
const verticalMissing = [];
for (const b of buildings) {
  if (!isEnterable(b) || isSafehouse(b)) continue;
  const ok = verticalEnts.some((p) => p[0] >= b.x0 - 800 && p[0] <= b.x1 + 800 && p[1] >= b.y0 - 800 && p[1] <= b.y1 + 800);
  if (!ok) verticalMissing.push({ x: Math.round((b.x0 + b.x1) / 2), y: Math.round((b.y0 + b.y1) / 2) });
}

function bboxOverlap(a, b, pad = 0) { return a.x0 < b.x1 + pad && a.x1 > b.x0 - pad && a.y0 < b.y1 + pad && a.y1 > b.y0 - pad; }
function distBox(a, b) {
  const dx = Math.max(a.x0 - b.x1, b.x0 - a.x1, 0);
  const dy = Math.max(a.y0 - b.y1, b.y0 - a.y1, 0);
  return Math.hypot(dx, dy);
}

// 1) 道路连通分量
const roadComps = [];
{
  const used = new Array(pavement.length).fill(false);
  for (let i = 0; i < pavement.length; i++) {
    if (used[i]) continue;
    const q = [i]; used[i] = true; const comp = [];
    while (q.length) {
      const k = q.pop(); comp.push(pavement[k]);
      for (let j = 0; j < pavement.length; j++) {
        if (used[j]) continue;
        if (bboxOverlap(pavement[k], pavement[j], 64)) { used[j] = true; q.push(j); }
      }
    }
    roadComps.push(comp);
  }
}
const _pavTotal = pavement.reduce((a, s) => a + s.area, 0);
const _mainComps = roadComps.filter((comp) => comp.reduce((a, s) => a + s.area, 0) > 0.2 * _pavTotal);

const roadBreak = Math.max(0, _mainComps.length - 1);
// 2) 建筑压路/贴路
const roadConflicts = [];
const _playerPos = player ? originOf(player) : null;
for (const b of buildings) {
  if (_playerPos && _playerPos[0] >= b.x0 && _playerPos[0] <= b.x1 && _playerPos[1] >= b.y0 && _playerPos[1] <= b.y1) continue;
  for (const r of roads) {
    const ix = Math.max(0, Math.min(b.x1, r.x1) - Math.max(b.x0, r.x0));
    const iy = Math.max(0, Math.min(b.y1, r.y1) - Math.max(b.y0, r.y0));
    if (ix * iy > 0.35 * (b.x1 - b.x0) * (b.y1 - b.y0)) { roadConflicts.push({ x: (b.x0 + b.x1) / 2, y: (b.y0 + b.y1) / 2, type: "overlap" }); break; }
  }
}
// 3) 建筑重叠
const bOverlaps = [];
for (let i = 0; i < buildings.length; i++) for (let j = i + 1; j < buildings.length; j++) {
  const a = buildings[i], b = buildings[j];
  const ix = Math.max(0, Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0));
  const iy = Math.max(0, Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0));
  const small = Math.min((a.x1 - a.x0) * (a.y1 - a.y0), (b.x1 - b.x0) * (b.y1 - b.y0));
  if (small > 0 && ix * iy > 0.9 * small) bOverlaps.push([i, j]);
}
// 4) 入口可达：楼 600u 内有门
const isolated = [];
for (const b of buildings) {
  if (!isEnterable(b) || isSafehouse(b)) continue;
  const nearRoad = roads.some((r) => distBox(b, r) < 2500);
  const ok = !nearRoad || doorRecs.some((d) => d.p[0] >= b.x0 - 250 && d.p[0] <= b.x1 + 250 && d.p[1] >= b.y0 - 250 && d.p[1] <= b.y1 + 250);
  if (!ok) isolated.push({ x: Math.round((b.x0 + b.x1) / 2), y: Math.round((b.y0 + b.y1) / 2) });
}
// 5) 楼梯是否在楼内
const stairOutside = [];
for (const s of stairs) {
  const cx = (s.x0 + s.x1) / 2, cy = (s.y0 + s.y1) / 2;
  const inside = buildings.some((b) => cx >= b.x0 - 16 && cx <= b.x1 + 16 && cy >= b.y0 - 16 && cy <= b.y1 + 16);
  if (!inside) { const nearDoor = doorRecs.some((d) => Math.hypot(d.p[0] - cx, d.p[1] - cy) < 1200); if (!nearDoor) stairOutside.push({ x: Math.round(cx), y: Math.round(cy) }); }
}
// 6) 门 yaw 异常
const yawBad = doorRecs.filter((d) => !(d.yaw >= 0 && d.yaw < 360));

const summary = {
  name, roads: roads.length, roadComponents: roadComps.length, roadBreak,
  buildings: buildings.length, buildingOverlaps: bOverlaps.length,
  roadConflicts: roadConflicts.length, isolatedBuildings: isolated.length,
  doors: doorRecs.length, doorYawBad: yawBad.length,
  stairs: stairs.length, stairsOutside: stairOutside.length, verticalChannels: verticalEnts.length, verticalMissing: verticalMissing.length,
  lamps: lamps.length,
  player: player ? originOf(player) : null,
};

// —— 俯视 PNG（纯 Node 光栅 + PNG 编码）——
const W = 1600, H = 1600, PAD = 40;
let gx0 = Infinity, gy0 = Infinity, gx1 = -Infinity, gy1 = -Infinity;
for (const s of [...roads, ...buildings, ...stairs, ...waters]) {
  gx0 = Math.min(gx0, s.x0); gy0 = Math.min(gy0, s.y0); gx1 = Math.max(gx1, s.x1); gy1 = Math.max(gy1, s.y1);
}
if (!Number.isFinite(gx0)) { gx0 = -1000; gy0 = -1000; gx1 = 1000; gy1 = 1000; }
const scale = Math.min((W - PAD * 2) / (gx1 - gx0), (H - PAD * 2) / (gy1 - gy0));
const tx = (x) => Math.round(PAD + (x - gx0) * scale);
const ty = (y) => Math.round(H - PAD - (y - gy0) * scale);
const px = new Uint8Array(W * H * 3).fill(24);
function setPx(x, y, c) { if (x < 0 || y < 0 || x >= W || y >= H) return; const i = (y * W + x) * 3; px[i] = c[0]; px[i + 1] = c[1]; px[i + 2] = c[2]; }
function rect(x0, y0, x1, y1, c, fill = false) {
  const ax = tx(x0), bx = tx(x1), ay = ty(y1), by = ty(y0);
  if (fill) { for (let y = Math.min(ay, by); y <= Math.max(ay, by); y++) for (let x = Math.min(ax, bx); x <= Math.max(ax, bx); x++) setPx(x, y, c); }
  else {
    for (let x = Math.min(ax, bx); x <= Math.max(ax, bx); x++) { setPx(x, ay, c); setPx(x, by, c); }
    for (let y = Math.min(ay, by); y <= Math.max(ay, by); y++) { setPx(ax, y, c); setPx(bx, y, c); }
  }
}
function dot(x, y, c, r = 4) { const cx = tx(x), cy = ty(y); for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) if (dx * dx + dy * dy <= r * r) setPx(cx + dx, cy + dy, c); }
for (const r of roads) rect(r.x0, r.y0, r.x1, r.y1, [70, 70, 75], true);
for (const w of waters) rect(w.x0, w.y0, w.x1, w.y1, [30, 70, 110], true);
for (const b of buildings) rect(b.x0, b.y0, b.x1, b.y1, [120, 170, 230], false);
for (const s of stairs) rect(s.x0, s.y0, s.x1, s.y1, [240, 160, 40], true);
for (const d of doorRecs) dot(d.p[0], d.p[1], [230, 60, 60], 4);
for (const l of lamps) { const p = originOf(l); if (p) dot(p[0], p[1], [250, 230, 80], 2); }
if (player) { const p = originOf(player); if (p) dot(p[0], p[1], [60, 240, 90], 7); }

function crc32(buf) { let c, crc = 0xffffffff; for (let n = 0; n < buf.length; n++) { c = (crc ^ buf[n]) & 0xff; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; crc = (crc >>> 8) ^ c; } return (crc ^ 0xffffffff) >>> 0; }
function chunk(type, data) {
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
  const td = Buffer.concat([Buffer.from(type, "ascii"), data]);
  const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td));
  return Buffer.concat([len, td, crc]);
}
const raw = Buffer.alloc((W * 3 + 1) * H);
for (let y = 0; y < H; y++) { raw[y * (W * 3 + 1)] = 0; Buffer.from(px.buffer, y * W * 3, W * 3).copy(raw, y * (W * 3 + 1) + 1); }
const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(W, 0); ihdr.writeUInt32BE(H, 4); ihdr[8] = 8; ihdr[9] = 2;
const png = Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk("IHDR", ihdr), chunk("IDAT", deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]);

const outDir = join(WORKSPACE_ROOT, "maps", "overviews");
mkdirSync(outDir, { recursive: true });
writeFileSync(join(outDir, `${name}.png`), png);
writeFileSync(join(outDir, `${name}.json`), JSON.stringify({ summary, buildings, roads, stairs, waters, doors: doorRecs.map((d) => ({ p: d.p, yaw: d.yaw })), lamps: lamps.map(originOf).filter(Boolean), player: player ? originOf(player) : null, issues: { roadConflicts, bOverlaps, isolated, verticalMissing, stairOutside, yawBad } }, null, 2));

const logLines = [
  `空间自检 ${name}: 道路 ${summary.roads}（连通分量 ${summary.roadComponents}，断点 ${summary.roadBreak}）`,
  `  楼体 ${summary.buildings} / 楼体重叠 ${summary.buildingOverlaps} / 压路 ${summary.roadConflicts}`,
  `  门 ${summary.doors}（yaw异常 ${summary.doorYawBad}） / 孤立无入口楼 ${summary.isolatedBuildings}`,
  `  楼梯 ${summary.stairs}（出楼体 ${summary.stairsOutside}） / 垂直通道 ${summary.verticalChannels}（无通道楼 ${summary.verticalMissing}） / 路灯 ${summary.lamps}`,
  `  玩家出生 ${summary.player ? summary.player.map((v) => Math.round(v)).join(",") : "无"}`,
  `  俯视图: maps/overviews/${name}.png`,
];
if (summary.roadBreak || summary.roadConflicts || summary.buildingOverlaps || summary.isolatedBuildings || summary.stairsOutside || summary.doorYawBad) {
  logLines.push("  ⚠ 存在问题，详见同目录 JSON issues");
}
writeFileSync(join(outDir, `${name}.log`), logLines.join("\n") + "\n", "utf8");
console.log(logLines.join("\n"));
















