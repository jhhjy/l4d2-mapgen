// 扫描所有 OSM 缓存，输出各自的数据经纬范围、建筑数量，找出能覆盖成都 c1/c2/c3 的那些
import { readdirSync, readFileSync, statSync } from "node:fs";

const cacheDir = "tool/.cache";
const files = readdirSync(cacheDir).filter((f) => f.startsWith("osm-") && f.endsWith(".json"));

// c1/c2/c3 目标 bbox（radius 110）
function bboxFromCenter(lat, lon, radiusM) {
  const dLat = radiusM / 110540;
  const dLon = radiusM / (111320 * Math.cos((lat * Math.PI) / 180));
  return { minLat: lat - dLat, minLon: lon - dLon, maxLat: lat + dLat, maxLon: lon + dLon };
}
const targets = {
  c1: bboxFromCenter(30.6495, 104.0655, 110),
  c2: bboxFromCenter(30.6516, 104.0655, 110),
  c3: bboxFromCenter(30.6537, 104.0655, 110),
};

const rows = [];
for (const f of files) {
  let data;
  try { data = JSON.parse(readFileSync(`${cacheDir}/${f}`, "utf8")); } catch { continue; }
  const els = data.elements || [];
  let minLat = Infinity, maxLat = -Infinity, minLon = Infinity, maxLon = -Infinity;
  let buildings = 0;
  for (const el of els) {
    if (el.type === "way" && Array.isArray(el.geometry)) {
      if (el.tags && el.tags.building) buildings++;
      for (const g of el.geometry) {
        if (g.lat < minLat) minLat = g.lat;
        if (g.lat > maxLat) maxLat = g.lat;
        if (g.lon < minLon) minLon = g.lon;
        if (g.lon > maxLon) maxLon = g.lon;
      }
    } else if (el.lat !== undefined) {
      if (el.lat < minLat) minLat = el.lat;
      if (el.lat > maxLat) maxLat = el.lat;
      if (el.lon < minLon) minLon = el.lon;
      if (el.lon > maxLon) maxLon = el.lon;
    }
  }
  if (!isFinite(minLat)) continue;
  const covers = {};
  for (const [k, t] of Object.entries(targets)) {
    covers[k] = minLat <= t.minLat && maxLat >= t.maxLat && minLon <= t.minLon && maxLon >= t.maxLon ? "COVER" : "";
  }
  rows.push({ f, minLat, minLon, maxLat, maxLon, buildings, covers, size: statSync(`${cacheDir}/${f}`).size });
}

// 只打印与成都（约 30.5~30.8, 103.9~104.2）有交集或全落在周边的
for (const r of rows.filter((r) => r.maxLat > 30.3 && r.minLat < 30.9 && r.maxLon > 103.9 && r.minLon < 104.2)) {
  const tag = [r.covers.c1, r.covers.c2, r.covers.c3].filter(Boolean).join(",") || "-";
  console.log(
    `${r.f}  lat[${r.minLat.toFixed(5)},${r.maxLat.toFixed(5)}] lon[${r.minLon.toFixed(5)},${r.maxLon.toFixed(5)}]  bld=${String(r.buildings).padStart(5)}  size=${r.size}  ${tag}`
  );
}
console.log("--- targets ---");
for (const [k, t] of Object.entries(targets)) {
  console.log(`${k}: lat[${t.minLat.toFixed(5)},${t.maxLat.toFixed(5)}] lon[${t.minLon.toFixed(5)},${t.maxLon.toFixed(5)}]`);
}
