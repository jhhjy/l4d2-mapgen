const fs = require("fs");

// 1) 清单改成 DPI 不感知：让 Windows 整体缩放窗口位图，
//    避免"字体按 DPI 放大、但代码里的像素宽度没跟着放大"导致的文字截断。
const mf = "tool/app.manifest";
let m = fs.readFileSync(mf, "utf8");
m = m.replace(/  <application xmlns="urn:schemas-microsoft-com:asm.v3">[\s\S]*?<\/application>\n/, "");
if (!m.includes("dpiAware")) console.log("manifest: dpiAware 块已移除（默认不感知 DPI）");
fs.writeFileSync(mf, m);

// 2) 标签/复选框改成 AutoSize，宽度参数只作为回退
const p = "tool/MapGenApp.cs";
let t = fs.readFileSync(p, "utf8");
if (!t.includes("// AutoSize 优先")) {
  t = t.replace(/static Label L\(string text, int x, int y, int w\) =>[^;]*;/,
    "static Label L(string text, int x, int y, int w) => new Label { Text = text, Location = new Point(x, y), AutoSize = true, Width = w };  // AutoSize 优先，w 仅作参考");
  t = t.replace(/static CheckBox C\(string text, int x, int y, int w, bool v\) =>[^;]*;/,
    "static CheckBox C(string text, int x, int y, int w, bool v) => new CheckBox { Text = text, Location = new Point(x, y), Checked = v, AutoSize = true, Width = w };  // AutoSize 优先");
  fs.writeFileSync(p, t);
  console.log("L/C helpers: AutoSize");
}
