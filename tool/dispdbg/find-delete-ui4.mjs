import fs from "node:fs";
const p = "C:/Users/<user>/AppData/Local/Programs/agent-workspace/resources/app.asar";
const s = fs.readFileSync(p, "utf8");
const pats = ["归档", "Archive session", "archiveSession", "删除会话", "deleteSession", "session.delete", "会话列表"];
for (const pat of pats) {
  let i = 0, n = 0;
  while ((i = s.indexOf(pat, i)) >= 0 && n < 6) {
    const line = (s.slice(0, i).match(/\n/g) || []).length + 1;
    console.log("---", pat, "@line", line);
    console.log(JSON.stringify(s.slice(Math.max(0, i - 240), i + 300)));
    i += pat.length; n++;
  }
}
