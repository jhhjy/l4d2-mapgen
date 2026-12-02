const fs = require("fs");
const p = "tool/MapGenApp.cs";
let t = fs.readFileSync(p, "utf8");
if (t.includes("runtime\\\\node.exe") || t.includes("runtime\\node.exe")) { console.log("already patched"); process.exit(0); }

// 在 Run() 里优先用随包携带的 node
const anchor = "        void Run(string label, string exe, string args)";
if (!t.includes(anchor)) { console.log("anchor missing"); process.exit(1); }
const inject = `        void Run(string label, string exe, string args)
        {
            // 一体化包：优先使用随包携带的 node（runtime\\node.exe），没有就用系统的
            if (exe == "node")
            {
                string bundled = Path.Combine(root, @"runtime\\node.exe");
                if (File.Exists(bundled)) exe = bundled;
            }`;
t = t.replace(anchor + "\n        {", inject);
fs.writeFileSync(p, t);
console.log("bundled node support added");
