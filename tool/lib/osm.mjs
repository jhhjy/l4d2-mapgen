// tool/lib/osm.mjs —— 从 OpenStreetMap 取真实图层（Overpass API，磁盘缓存 + 多镜像重试）
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

// 【R647】仓库内置离线复现夹具：默认中心与正式 18 图参数命中的文件名与 tool/.cache 相同。
// 夹具随源码交付、只读且优先于未跟踪缓存，确保干净克隆断网时仍能复现 wheat 三图 canonical VMF。
const FIXTURE_DIR = join(dirname(fileURLToPath(import.meta.url)), "..", "fixtures", "offline-cache");

const MIRRORS = [
  "https://overpass-api.de/api/interpreter",
  "https://overpass.kumi.systems/api/interpreter",
  "https://overpass.private.coffee/api/interpreter",
];

function cacheKey(q) {
  return createHash("sha256").update(q).digest("hex").slice(0, 16);
}

export async function overpass(query, { cacheDir = "tool/.cache", useCache = true, timeoutMs = 120000, preferFixture = true, fixtureDir = FIXTURE_DIR } = {}) {
  const key = cacheKey(query);
  const file = join(cacheDir, `osm-${key}.json`);
  const fixtureFile = join(fixtureDir, `osm-${key}.json`);
  // 【R647】canonical 离线夹具优先：同一默认查询不再受机器上过期缓存或外网数据漂移影响
  if (preferFixture && existsSync(fixtureFile)) {
    try {
      return { data: JSON.parse(readFileSync(fixtureFile, "utf8")), cached: true, fixture: true };
    } catch (e) {
      throw new Error(`仓库 OSM 离线夹具损坏：${fixtureFile}（${e.message}）`);
    }
  }
  if (useCache && existsSync(file)) {
    return { data: JSON.parse(readFileSync(file, "utf8")), cached: true, fixture: false };
  }
  mkdirSync(cacheDir, { recursive: true });

  let lastErr = null;
  for (const url of MIRRORS) {
    for (let attempt = 1; attempt <= 2; attempt++) {
      try {
        const ctrl = new AbortController();
        const timer = setTimeout(() => ctrl.abort(), timeoutMs);
        const r = await fetch(url, {
          method: "POST",
          headers: { "content-type": "application/x-www-form-urlencoded", "user-agent": "l4d2-coord2map/1.1" },
          body: "data=" + encodeURIComponent(query),
          signal: ctrl.signal,
        });
        clearTimeout(timer);
        const text = await r.text();
        if (r.status !== 200) { lastErr = new Error(`HTTP ${r.status} @ ${url}: ${text.slice(0, 160)}`); continue; }
        const data = JSON.parse(text);
        writeFileSync(file, JSON.stringify(data), "utf8");
        return { data, cached: false };
      } catch (e) {
        lastErr = e;
      }
    }
  }
  throw new Error(`Overpass 全部镜像失败：${lastErr?.message || "未知错误"}`);
}

const BBOX = (b) => `${b.minLat},${b.minLon},${b.maxLat},${b.maxLon}`;

/** 一次性取回所有需要的图层 */
export async function fetchScene(bbox, opts = {}) {
  const bb = BBOX(bbox);
  const q = `[out:json][timeout:120];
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

  const { data, cached, fixture = false } = await overpass(q, opts);
  const scene = { buildings: [], roads: [], waters: [], greens: [], trees: [], lamps: [], barriers: [], stations: [], cached, fixture };
  for (const el of data.elements || []) {
    const tags = el.tags || {};
    if (el.type === "way" && Array.isArray(el.geometry)) {
      const pts = el.geometry.map((g) => [g.lat, g.lon]);
      if (tags.building) scene.buildings.push({ id: el.id, tags, ring: pts });
      else if (tags.highway) scene.roads.push({ id: el.id, tags, line: pts });
      else if (tags.natural === "water" || tags.waterway === "riverbank") scene.waters.push({ id: el.id, tags, ring: pts });
      else if (tags.landuse || tags.leisure) scene.greens.push({ id: el.id, tags, ring: pts });
      else if (tags.barrier) scene.barriers.push({ id: el.id, tags, line: pts });
      if (tags.railway === "station" || tags.public_transport === "station" || tags.station === "subway" || tags.amenity === "bus_station") {
        scene.stations.push({ id: el.id, tags, ring: pts });
      }
    } else if (el.type === "node") {
      if (tags.natural === "tree") scene.trees.push({ id: el.id, lat: el.lat, lon: el.lon, tags });
      else if (tags.highway === "street_lamp") scene.lamps.push({ id: el.id, lat: el.lat, lon: el.lon, tags });
      else if (tags.railway === "station" || tags.public_transport === "station" || tags.station === "subway" || tags.amenity === "bus_station") {
        scene.stations.push({ id: el.id, lat: el.lat, lon: el.lon, tags });
      }
    }
  }
  return scene;
}
