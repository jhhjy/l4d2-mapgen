import { mkdirSync, writeFileSync } from "node:fs";

const ids = [
  "1g6XI4yauA0","xtBHyzXssRw","tS-vblWKesA","gu9Xm5hk5ys","UxYeJb-nx2A","LoEgHv9sKFw",
  "rM-kIBIR8_0","1dm9IfA5JWQ","FBRbqWum5LM","rPJhy8egAJE","fmhSvN6c4JQ","AuaXz7cgYOs",
  "bmHznXkZOHc","4epGqUeOfjA","Wxu82f_4IsM","vwH4KIHLD9A","mQmdUp_xcQ4","S7MKIiZDFTc",
  "41Hr8a2sBNw","41Izh4GebSU","MaYSAKrvNEw","a0ZIwqzllZk","Wiq7ZEdBVAE","ZN1IZdQoFPA",
  "9UCfbhhL2Ik","k2bmvPFtBbs","mntZHa8muCQ","clHuIRLnQkM"
];
const OUT = "reports/yt_transcripts";
mkdirSync(OUT, { recursive: true });

async function get(url) {
  const r = await fetch(url, { headers: { "User-Agent": "Mozilla/5.0", "Accept-Language": "en-US,en;q=0.9" } });
  return r.text();
}

async function one(id, i) {
  try {
    const html = await get(`https://www.youtube.com/watch?v=${id}&hl=en`);
    const title = (html.match(/<title>(.*?)<\/title>/s)?.[1] || id).replace(/&amp;/g, "&");
    const m = html.match(/"captionTracks":(\[.*?\])/s);
    let tracks = [];
    if (m) { try { tracks = JSON.parse(m[1]); } catch {} }
    const en = tracks.find(t => /^en/.test(t.languageCode)) || tracks[0];
    let text = "";
    if (en?.baseUrl) {
      const capUrl = en.baseUrl + "&fmt=json3";
      const raw = await get(capUrl);
      try {
        const j = JSON.parse(raw);
        text = (j.events || []).map(e => (e.segs || []).map(s => s.utf8 || "").join("")).join("\n").replace(/\n+/g, "\n");
      } catch { text = raw; }
    }
    writeFileSync(`${OUT}/${String(i + 1).padStart(2, "0")}_${id}.txt`, `TITLE: ${title}\n\n${text}\n`, "utf8");
    console.log(`${i + 1}/28 ${id} ${title.slice(0, 70)} chars=${text.length}`);
  } catch (e) {
    console.log(`${i + 1}/28 ${id} FAIL ${e.message}`);
  }
}

const concurrency = 4;
let next = 0;
await Promise.all(Array.from({ length: concurrency }, async () => {
  while (next < ids.length) {
    const i = next++;
    await one(ids[i], i);
  }
}));
console.log("done");
