import fs from "node:fs";
const p = "C:/Users/<user>/AppData/Local/Programs/agent-workspace/resources/app.asar";
const s = fs.readFileSync(p, "utf8");
const pats = ["session.delete", "Delete session", "删除会话", "删除此会话", "deleteSession"];
for (const pat of pats) {
  let i = 0, n = 0;
  while ((i = s.indexOf(pat, i)) >= 0 && n < 4) {
    const line = (s.slice(0, i).match(/\n/g) || []).length + 1;
    console.log("---", pat, "@line", line);
    console.log(JSON.stringify(s.slice(Math.max(0, i - 220), i + 280)));
    i += pat.length; n++;
  }
}
// 找含「删除」的短行
const lines = s.split("\n");
let c = 0;
for (const ln of lines) {
  if (ln.includes("删除") && ln.length < 500) {
    console.log("LOCALE?", JSON.stringify(ln.trim().slice(0, 300)));
    if (++c > 10) break;
  }
}
