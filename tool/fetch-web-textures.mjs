// tool/fetch-web-textures.mjs —— 联网抓取真实照片，生成"近似"贴图（VTF + VMT）
//
// 为什么：官方素材里没有的（比如中式临街立面、南宁街景），用网上免费授权的真实照片
//         裁切成方块、缩放到 512，直接做成 Source 贴图，比程序化噪声更接近实景。
//
// 来源：Wikimedia Commons（免费授权，无需密钥）；只用其中公有领域/CC 授权图片，
//       并把标题/作者/许可/来源 URL 记录到 attributions.json（便于署名与合规）。
//
// 流程：Commons 搜索 → 下载 → PowerShell(System.Drawing) 裁成正方形并缩放成原始 RGB
//        → Node 写 VTF（自研写出器）→ 写 VMT。
//
// 用法：
//   node tool/fetch-web-textures.mjs                     # 默认抓 4 类
//   node tool/fetch-web-textures.mjs --query "facade:Chinese shopfront"
//   node tool/fetch-web-textures.mjs --size 512 --list

import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, writeFileSync, readFileSync, rmSync, statSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { buildVtf, validateVtf } from "./lib/vtf.mjs";

const args = process.argv.slice(2);
const get = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const SIZE = Number(get("--size", 512));
const OUTDIR = join("tool", "generated", "materials", "web");
const CACHE = join("tool", ".cache", "web");
const UA = "l4d2-mapgen/2.0 (asset fetch; contact: local)";

const TARGETS = [
  { name: "facade_concrete", query: "concrete wall texture grey", surface: "concrete" },
  { name: "facade_tile", query: "ceramic wall tiles building facade", surface: "tile" },
  { name: "shopfront", query: "Chinese shop storefront street", surface: "metal" },
  { name: "pavement", query: "pavement tiles sidewalk texture", surface: "concrete" },
  { name: "asphalt", query: "asphalt road texture", surface: "asphalt" },
  { name: "window_glass", query: "glass window building facade", surface: "glass" },
];

async function commonsSearch(query) {
  const url = "https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search" +
    "&gsrnamespace=6&gsrlimit=12&gsrsearch=" + encodeURIComponent(query) +
    "&prop=imageinfo&iiprop=url|extmetadata|size&iiurlwidth=1024";
  const r = await fetch(url, { headers: { "user-agent": UA } });
  if (!r.ok) throw new Error("Commons API HTTP " + r.status);
  const j = await r.json();
  const pages = j.query && j.query.pages ? Object.values(j.query.pages) : [];
  const out = [];
  for (const p of pages) {
    const ii = p.imageinfo && p.imageinfo[0];
    if (!ii || !ii.url) continue;
    const clean = String(ii.url).split("?")[0];
    if (!/\.(jpe?g|png)$/i.test(clean)) continue;
    const md = ii.extmetadata || {};
    out.push({
      title: p.title, url: ii.thumburl || ii.url, width: ii.width, height: ii.height,
      author: (md.Artist && md.Artist.value || "").replace(/<[^>]+>/g, "").trim(),
      license: (md.LicenseShortName && md.LicenseShortName.value) || "",
      credit: (md.Credit && md.Credit.value || "").replace(/<[^>]+>/g, "").trim(),
      page: ii.descriptionurl || "",
    });
  }
  return out;
}

const PS_HELPER = String.raw`
param([string]$In,[string]$Out,[int]$Size=512)
Add-Type -AssemblyName System.Drawing
$img = [System.Drawing.Image]::FromFile($In)
try {
  $side = [Math]::Min($img.Width, $img.Height)
  $sx = [int](($img.Width - $side) / 2); $sy = [int](($img.Height - $side) / 2)
  $bmp = New-Object System.Drawing.Bitmap $Size, $Size
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.InterpolationMode = 'HighQualityBicubic'
  $g.DrawImage($img, (New-Object System.Drawing.Rectangle 0,0,$Size,$Size), (New-Object System.Drawing.Rectangle $sx,$sy,$side,$side), 'Pixel')
  $g.Dispose()
  $bd = $bmp.LockBits((New-Object System.Drawing.Rectangle 0,0,$Size,$Size), 'ReadOnly', [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
  $bytes = New-Object byte[] ($bd.Stride * $Size)
  [System.Runtime.InteropServices.Marshal]::Copy($bd.Scan0, $bytes, 0, $bytes.Length)
  $bmp.UnlockBits($bd); $bmp.Dispose()
  [System.IO.File]::WriteAllBytes($Out, $bytes)
} finally { $img.Dispose() }
`;

function ensureHelper() {
  mkdirSync(CACHE, { recursive: true });
  const p = join(CACHE, "img2raw.ps1");
  if (!existsSync(p)) writeFileSync(p, "\uFEFF" + PS_HELPER, "utf8");
  return p;
}

async function main() {
  if (args.includes("--list")) {
    if (!existsSync(OUTDIR)) { console.log("还没有抓取任何贴图。"); return; }
    for (const f of readdirSync(OUTDIR)) console.log("  " + f);
    return;
  }
  mkdirSync(OUTDIR, { recursive: true });
  mkdirSync(CACHE, { recursive: true });
  const helper = ensureHelper();
  const attrib = [];
  let ok = 0, fail = 0;

  const custom = get("--query", null);
  const targets = custom ? [{ name: custom.split(":")[0], query: custom.split(":")[1] || custom, surface: "concrete" }] : TARGETS;

  for (const t of targets) {
    try {
      console.log(`[web] 搜索：${t.query}`);
      const cands = await commonsSearch(t.query);
      if (!cands.length) { console.log("  没找到候选"); fail++; continue; }
      // 优先选接近正方形、尺寸>=600 的
      cands.sort((a, b) => {
        const sa = Math.abs(1 - a.width / a.height) + (Math.min(a.width, a.height) < 600 ? 1 : 0);
        const sb = Math.abs(1 - b.width / b.height) + (Math.min(b.width, b.height) < 600 ? 1 : 0);
        return sa - sb;
      });
      const pick = cands[0];
      console.log(`  选用：${pick.title}  ${pick.width}x${pick.height}  许可=${pick.license || "?"}`);

      const imgPath = join(CACHE, t.name + ".img");
      const rawPath = join(CACHE, t.name + ".raw");
      const r = await fetch(pick.url, { headers: { "user-agent": UA } });
      if (!r.ok) throw new Error("下载失败 HTTP " + r.status);
      writeFileSync(imgPath, Buffer.from(await r.arrayBuffer()));

      execFileSync("powershell", ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", helper, "-In", imgPath, "-Out", rawPath, "-Size", String(SIZE)],
        { stdio: "pipe", timeout: 60000 });

      const raw = readFileSync(rawPath);
      if (raw.length !== SIZE * SIZE * 3) throw new Error("缩放结果尺寸不符：" + raw.length);
      // raw 是 BGR（Format24bppRgb 在文件里的顺序其实也是 BGR）
      const buf = buildVtf(SIZE, SIZE, (u, v) => {
        const x = Math.min(SIZE - 1, Math.floor(u * SIZE));
        const y = Math.min(SIZE - 1, Math.floor(v * SIZE));
        const i = (y * SIZE + x) * 3;
        return [raw[i + 2], raw[i + 1], raw[i]]; // BGR -> RGB
      }, { srgb: true, mipmaps: true });
      const v = validateVtf(buf);
      if (!v.ok) throw new Error("VTF 自检失败：" + v.why);
      writeFileSync(join(OUTDIR, t.name + ".vtf"), buf);
      writeFileSync(join(OUTDIR, t.name + ".vmt"),
        `"LightmappedGeneric"\n{\n    "$basetexture" "web/${t.name}"\n    "$surfaceprop" "${t.surface}"\n}\n`, "utf8");
      attrib.push({ name: t.name, query: t.query, title: pick.title, license: pick.license, author: pick.author, page: pick.page });
      console.log(`  ✅ web/${t.name}  (${(statSync(join(OUTDIR, t.name + ".vtf")).size / 1024).toFixed(0)} KB)`);
      ok++;
      rmSync(imgPath, { force: true }); rmSync(rawPath, { force: true });
    } catch (e) {
      console.log("  ❌ " + e.message);
      fail++;
    }
  }
  writeFileSync(join(OUTDIR, "attributions.json"), JSON.stringify({ generatedAt: new Date().toISOString(), items: attrib }, null, 2), "utf8");
  const total = existsSync(OUTDIR) ? readdirSync(OUTDIR).filter((f) => f.endsWith(".vtf")).reduce((n, f) => n + statSync(join(OUTDIR, f)).size, 0) : 0;
  console.log(`\n完成：成功 ${ok}，失败 ${fail}；VTF 合计 ${(total / 1024 / 1024).toFixed(2)} MB`);
  console.log(`输出：${OUTDIR}（含 attributions.json 授权记录）`);
}

main().catch((e) => { console.error("失败：" + e.message); process.exit(1); });
