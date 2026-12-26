// tool/lib/dem.mjs —— 真实高程（DEM）取样：AWS Terrarium 地形瓦片，免密钥
//
// 瓦片：https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png
// 编码：elevation(米) = R*256 + G + B/256 - 32768
// 分辨率：z=15 在赤道约 4.8 m/px；纬度 22°（南宁）约 4.4 m/px，足够做地形起伏。
//
// 输出一个采样器：sample(lat, lon) → 海拔（米）。带磁盘缓存（PNG 原样存），
// 同一瓦片只下一次；内存里只保留当前用到的瓦片（按需加载、LRU 上限）。

import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { decodePng, pixelAt } from "./png.mjs";

const TILE = 256;
const CACHE = "tool/.cache/dem";
// 【R647】随仓库分发的默认中心离线 DEM 夹具（只读）：干净克隆断网也能复现正式 18 图的真实高程。
// 文件名与 tool/.cache/dem 一致，命中时优先于未跟踪缓存，且不会在工作区补写 .cache。
const FIXTURE_DIR = join(dirname(fileURLToPath(import.meta.url)), "..", "fixtures", "offline-cache", "dem");
const MAX_TILES = 128; // 内存里最多保留多少张瓦片（256×256×4 ≈ 256KB/张 ≈ 32MB 上限）

function lonLatToTile(lat, lon, z) {
  const n = 2 ** z;
  const x = Math.floor(((lon + 180) / 360) * n);
  const latRad = (lat * Math.PI) / 180;
  const y = Math.floor(((1 - Math.log(Math.tan(latRad) + 1 / Math.cos(latRad)) / Math.PI) / 2) * n);
  return { x: Math.max(0, Math.min(n - 1, x)), y: Math.max(0, Math.min(n - 1, y)) };
}

/** 经纬度 → 瓦片内像素坐标（含小数） */
function lonLatToTilePixel(lat, lon, z, tx, ty) {
  const n = 2 ** z;
  const fx = ((lon + 180) / 360) * n - tx;
  const latRad = (lat * Math.PI) / 180;
  const fy = ((1 - Math.log(Math.tan(latRad) + 1 / Math.cos(latRad)) / Math.PI) / 2) * n - ty;
  return { px: fx * TILE, py: fy * TILE };
}

export class DemSampler {
  constructor({ zoom = 15, cacheDir = CACHE, timeoutMs = 10000 } = {}) {
    this.z = zoom;
    this.cacheDir = cacheDir;
    this.timeoutMs = timeoutMs;
    this.tiles = new Map(); // "z/x/y" → image
    this.order = [];
    this.fetched = 0;
    this.failed = 0;
    this.fixtureHits = 0; // 【R647】命中仓库离线夹具的瓦片次数，供日志与验收识别
  }

  tilePath(x, y) {
    return join(this.cacheDir, `${this.z}_${x}_${y}.png`);
  }

  // 【R647】仓库离线夹具路径：与缓存同样的 z_x_y.png 命名
  fixturePath(x, y) {
    return join(FIXTURE_DIR, `${this.z}_${x}_${y}.png`);
  }

  async ensureTile(x, y) {
    const key = `${this.z}/${x}/${y}`;
    if (this.tiles.has(key)) return this.tiles.get(key);
    const file = this.tilePath(x, y);
    let buf = null;
    const fixtureFile = this.fixturePath(x, y);
    // 【R647】canonical 离线瓦片优先，避免干净克隆或无网络环境退回 0m 或下载到漂移数据
    if (existsSync(fixtureFile)) {
      const fb = readFileSync(fixtureFile);
      if (fb.length <= 100 || fb[0] !== 0x89 || fb[1] !== 0x50) {
        throw new Error(`仓库 DEM 离线夹具损坏：${fixtureFile}（${fb.length} B）`);
      }
      buf = fb;
      this.fixtureHits++;
    }
    if (!buf && existsSync(file) && readFileSync(file).length > 100) {
      buf = readFileSync(file);
    }
    if (!buf) {
      mkdirSync(this.cacheDir, { recursive: true });
      const url = `https://s3.amazonaws.com/elevation-tiles-prod/terrarium/${this.z}/${x}/${y}.png`;
      // 【R642】下载失败必须重试，不能一次失败就把瓦片当 0m：
      // 实测城市默认中心一次瞬时失败导致半幅地形 0m、整图 topZ 偏移 +2933、VMF 与正式终版不一致。
      let lastErr = '';
      for (let attempt = 1; attempt <= 3; attempt++) {
        try {
          const ctrl = new AbortController();
          const timer = setTimeout(() => ctrl.abort(), Math.max(this.timeoutMs, 15000));
          let r;
          try {
            r = await fetch(url, { signal: ctrl.signal, headers: { "user-agent": "l4d2-coord2map/1.2" } });
          } finally {
            clearTimeout(timer);
          }
          if (r.status !== 200) {
            lastErr = `HTTP ${r.status}`;
          } else {
            const candidate = Buffer.from(await r.arrayBuffer());
            // PNG 签名 + 体积校验，避免把错误页/截断缓存当瓦片写盘
            if (candidate.length <= 100 || candidate[0] !== 0x89 || candidate[1] !== 0x50) {
              lastErr = `响应不是有效 PNG（${candidate.length} B）`;
            } else {
              buf = candidate;
              writeFileSync(file, buf);
              this.fetched++;
              lastErr = '';
              break;
            }
          }
        } catch (e) {
          lastErr = e && e.message ? e.message : String(e);
        }
        if (attempt < 3) await new Promise((resolve) => setTimeout(resolve, 500 * attempt));
      }
      if (!buf) {
        this.failed++;
        console.warn(`⚠ DEM 瓦片下载失败（已重试 3 次）：${url}（${lastErr}）`);
        return null;
      }
    }
    const img = decodePng(buf);
    this.tiles.set(key, img);
    this.order.push(key);
    while (this.order.length > MAX_TILES) {
      const old = this.order.shift();
      this.tiles.delete(old);
    }
    return img;
  }

  /** 采样海拔（米）。失败返回 null */
  async sample(lat, lon) {
    const { x, y } = lonLatToTile(lat, lon, this.z);
    const img = await this.ensureTile(x, y);
    if (!img) return null;
    const { px, py } = lonLatToTilePixel(lat, lon, this.z, x, y);
    const ix = Math.max(0, Math.min(img.width - 1, Math.round(px)));
    const iy = Math.max(0, Math.min(img.height - 1, Math.round(py)));
    const [r, g, b] = pixelAt(img, ix, iy);
    return r * 256 + g + b / 256 - 32768;
  }

  /** 预算某个经纬度矩形覆盖的瓦片，并发预取（速度关键：串行下载会把整张图拖死） */
  async prefetchRect(rect, { concurrency = 6, onProgress } = {}) {
    const a = lonLatToTile(rect.maxLat, rect.minLon, this.z);
    const b = lonLatToTile(rect.minLat, rect.maxLon, this.z);
    const x0 = Math.min(a.x, b.x), x1 = Math.max(a.x, b.x);
    const y0 = Math.min(a.y, b.y), y1 = Math.max(a.y, b.y);
    const list = [];
    for (let x = x0; x <= x1; x++) for (let y = y0; y <= y1; y++) list.push([x, y]);
    const total = list.length;
    let done = 0;
    const worker = async () => {
      while (list.length) {
        const [x, y] = list.shift();
        await this.ensureTile(x, y);
        done++;
        if (onProgress) onProgress(done, total);
      }
    };
    await Promise.all(Array.from({ length: Math.min(concurrency, total) }, worker));
    return { tiles: total, fetched: this.fetched, failed: this.failed };
  }

  /** 批量采样网格：返回 {nx, ny, heights: Float32Array, min, max} */
  async sampleGrid(bbox, nx, ny) {
    const heights = new Float32Array(nx * ny);
    let min = Infinity, max = -Infinity, ok = 0;
    for (let j = 0; j < ny; j++) {
      const lat = bbox.minLat + ((bbox.maxLat - bbox.minLat) * j) / (ny - 1);
      for (let i = 0; i < nx; i++) {
        const lon = bbox.minLon + ((bbox.maxLon - bbox.minLon) * i) / (nx - 1);
        const h = await this.sample(lat, lon);
        const v = h === null ? 0 : h;
        if (h !== null) { ok++; if (v < min) min = v; if (v > max) max = v; }
        heights[j * nx + i] = v;
      }
    }
    if (!ok) return { nx, ny, heights, min: 0, max: 0, ok: false };
    return { nx, ny, heights, min, max, ok: true };
  }
}
