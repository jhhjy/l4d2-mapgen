import { mkdirSync, writeFileSync } from "node:fs";
import { execFileSync } from "node:child_process";

const ids = [
  "1g6XI4yauA0","xtBHyzXssRw","tS-vblWKesA","gu9Xm5hk5ys","UxYeJb-nx2A","LoEgHv9sKFw",
  "rM-kIBIR8_0","1dm9IfA5JWQ","FBRbqWum5LM","rPJhy8egAJE","fmhSvN6c4JQ","AuaXz7cgYOs",
  "bmHznXkZOHc","4epGqUeOfjA","Wxu82f_4IsM","vwH4KIHLD9A","mQmdUp_xcQ4","S7MKIiZDFTc",
  "41Hr8a2sBNw","41Izh4GebSU","MaYSAKrvNEw","a0ZIwqzllZk","Wiq7ZEdBVAE","ZN1IZdQoFPA",
  "9UCfbhhL2Ik","k2bmvPFtBbs","mntZHa8muCQ","clHuIRLnQkM"
];
const OUT = "reports/yt_transcripts";
mkdirSync(OUT, { recursive: true });

function curl(url) {
  return execFileSync("curl.exe", ["-sL", "--max-time", "45", "-A", "Mozilla/5.0", url], { maxBuffer: 64 * 1024 * 1024 }).toString("utf8");
}

for (let i = 0; i < ids.length; i++) {
  const id = ids[i];
  try {
    const html = curl(`https://www.youtube.com/watch?v=${id}&hl=en`);
    const title = (html.match(/<title>(.*?)<\/title>/s)?.[1] || id).replace(/&amp;/g, "&");
    const m = html.match(/"captionTracks":(\[.*?\])/s);
    let tracks = [];
    if (m) { try { tracks = JSON.parse(m[1]); } catch {} }
    const en = tracks.find(t => /^en/.test(t.languageCode)) || tracks[0];
    let text = "";
    if (en?.baseUrl) {
      const raw = curl(en.baseUrl + "&fmt=json3");
      try {
        const j = JSON.parse(raw);
        text = (j.events || []).map(e => (e.segs || []).map(s => s.utf8 || "").join("")).join("\n").replace(/\n+/g, "\n");
      } catch { text = raw; }
    }
    writeFileSync(`${OUT}/${String(i + 1).padStart(2, "0")}_${id}.txt`, `TITLE: ${title}\n\n${text}\n`, "utf8");
    console.log(`${i + 1}/28 ${id} ${title.slice(0, 60)} chars=${text.length}`);
  } catch (e) {
    console.log(`${i + 1}/28 ${id} FAIL ${e.message}`);
  }
}
console.log("done");
