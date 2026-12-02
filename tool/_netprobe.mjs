// 直连测试三个 overpass 镜像（不带代理），看当前网络真实状态
const MIRRORS = [
  "https://overpass-api.de/api/interpreter",
  "https://overpass.kumi.systems/api/interpreter",
  "https://overpass.private.coffee/api/interpreter",
];
const q = `[out:json][timeout:60];way["building"](30.6485,104.0643,30.6505,104.0666);out geom tags;`;

(async () => {
  for (const url of MIRRORS) {
    const t0 = Date.now();
    try {
      const ctrl = new AbortController();
      const timer = setTimeout(() => ctrl.abort(), 20000);
      const r = await fetch(url, {
        method: "POST",
        headers: { "content-type": "application/x-www-form-urlencoded", "user-agent": "l4d2-coord2map/1.1" },
        body: "data=" + encodeURIComponent(q),
        signal: ctrl.signal,
      });
      clearTimeout(timer);
      const text = await r.text();
      let nb = 0;
      try { nb = (JSON.parse(text).elements || []).filter((e) => e.tags && e.tags.building).length; } catch {}
      console.log(`${url}\n  status=${r.status}  time=${Date.now() - t0}ms  bytes=${text.length}  buildings=${nb}  head="${text.slice(0, 90).replace(/\n/g, " ")}"`);
    } catch (e) {
      console.log(`${url}\n  FAIL ${Date.now() - t0}ms  ${e.message}`);
    }
  }
})();
