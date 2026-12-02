const fs = require("fs");

// 1) 清单：改为 DPI 不感知（Windows 整体缩放窗口位图，字体与像素宽度一起缩放，杜绝截断）
const mf = "tool/app.manifest";
let m = fs.readFileSync(mf, "utf8");
m = m.replace(/[ \t]*<application xmlns="urn:schemas-microsoft-com:asm.v3">[\s\S]*?<\/application>\r?\n/, "");
fs.writeFileSync(mf, m);
console.log("manifest dpiAware removed:", !m.includes("dpiAware"));

// 2) L / C 改 AutoSize（宽度参数保留但不再裁字）
const p = "tool/MapGenApp.cs";
let t = fs.readFileSync(p, "utf8");
const oldL = 'Label L(string t, int x, int y, int w) { return new Label { Text = t, Location = new Point(x, y), Size = new Size(w, 20) }; }';
const newL = 'Label L(string t, int x, int y, int w) { return new Label { Text = t, Location = new Point(x, y), AutoSize = true, MinimumSize = new Size(w, 20) }; }';
const oldC = 'CheckBox C(string t, int x, int y, int w, bool on) { return new CheckBox { Text = t, Location = new Point(x, y), Size = new Size(w, 22), Checked = on }; }';
const newC = 'CheckBox C(string t, int x, int y, int w, bool on) { return new CheckBox { Text = t, Location = new Point(x, y), AutoSize = true, MinimumSize = new Size(w, 22), Checked = on }; }';
if (!t.includes(oldL) || !t.includes(oldC)) { console.log("L/C anchor missing"); process.exit(1); }
t = t.replace(oldL, newL).replace(oldC, newC);
fs.writeFileSync(p, t);
console.log("L/C AutoSize applied");
