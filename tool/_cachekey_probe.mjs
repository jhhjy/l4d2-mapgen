// 探针：按历史参数复算 overpass query 的缓存 key，判断能否直接命中磁盘缓存（无需联网）
import { createHash } from "node:crypto";
import { readdirSync } from "node:fs";

const BBOX = (b) => `${b.minLat},${b.minLon},${b.maxLat},${b.maxLon}`;

function bboxFromCenter(lat, lon, radiusM) {
  const dLat = radiusM / 110540;
  const dLon = radiusM / (111320 * Math.cos((lat * Math.PI) / 180));
  return { minLat: lat - dLat, minLon: lon - dLon, maxLat: lat + dLat, maxLon: lon + dLon };
}

function query(b) {
  const bb = BBOX(b);
  return `[out:json][timeout:120];
(
  way["building"](${bb});
  way["highway"](${bb});
  way["natural"="water"](${bb});
  way["waterway"="riverbank"](${bb});
  way["landuse"~"^(grass|meadow|forest|recreation_ground|village_green)$"](${bb});
  way["leisure"~"^(park|garden|pitch)$"](${bb});
  node["natural"="tree"](${bb});
  node["highway"="street_lamp"](${bb});
  way["barrier"~"^(fence|wall|railing|guard_rail|hedge)$"](${bb});
  way["railway"~"^(station|halt)$"](${bb});
  node["railway"="station"](${bb});
  node["station"="subway"](${bb});
  node["public_transport"="station"](${bb});
  way["amenity"="bus_station"](${bb});
);
out geom tags;`;
}

const cases = [
  { n: "c1_r110", lat: 30.6495, lon: 104.0655, r: 110 },
  { n: "c2_r110", lat: 30.6516, lon: 104.0655, r: 110 },
  { n: "c3_r110", lat: 30.6537, lon: 104.0655, r: 110 },
  { n: "c1_r100", lat: 30.6495, lon: 104.0655, r: 100 },
  { n: "c2_r100", lat: 30.6516, lon: 104.0655, r: 100 },
  { n: "c3_r100", lat: 30.6537, lon: 104.0655, r: 100 },
  { n: "c1_r160", lat: 30.6495, lon: 104.0655, r: 160 },
];

const cacheDir = "tool/.cache";
let existing = [];
try { existing = readdirSync(cacheDir).filter((f) => f.startsWith("osm-") && f.endsWith(".json")); } catch (e) { console.log("cache dir unreadable:", e.message); }

const keys = new Set(existing.map((f) => f.replace(/^osm-/, "").replace(/\.json$/, "")));

for (const c of cases) {
  const b = bboxFromCenter(c.lat, c.lon, c.r);
  const key = createHash("sha256").update(query(b)).digest("hex").slice(0, 16);
  console.log(`${c.n.padEnd(9)} key=${key}  hit=${keys.has(key) ? "YES" : "no"}`);
}
console.log("cache files:", existing.length);
