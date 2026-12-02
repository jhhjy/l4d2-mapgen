import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const marker = 'doc.entity("logic_relay", { targetname: `${_en}_control_top` }';
if (!s.includes("_btn_top_call")) {
  const add = `// 第69批：顶层再放一组固定按钮，保证到顶后能叫回底层
              doc.brushEntity("func_button", { targetname: \`\${_en}_btn_top_call\`, wait: "1", speed: "5", lip: "0", spawnflags: "1024" }, [_ecx - 12, _ecy - 76, _ezTop + 48, _ecx + 12, _ecy - 64, _ezTop + 80], "models/props_buildables/buildable_button_red", [["OnPressed", \`\${_en}_control_bottom\`, "Trigger", "", "0", "-1"]]);
              doc.brushEntity("func_button", { targetname: \`\${_en}_btn_top_call2\`, wait: "1", speed: "5", lip: "0", spawnflags: "1024" }, [_ecx - 12, _ecy - 76, _ezTop + 8, _ecx + 12, _ecy - 64, _ezTop + 40], "models/props_buildables/buildable_button_red", [["OnPressed", \`\${_en}_control_top\`, "Trigger", "", "0", "-1"]]);
              ` + marker;
  s = s.replace(marker, add);
  writeFileSync(p, s, "utf8");
  console.log("added top call buttons");
} else console.log("already");
