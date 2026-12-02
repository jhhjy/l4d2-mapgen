import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
const lines = readFileSync(p, "utf8").split(/\r?\n/);
let start = -1, end = -1;
for (let i = 0; i < lines.length; i++) {
  if (start < 0 && lines[i].includes("cloneOfficialElevator(_ecx")) start = i;
  if (start >= 0 && lines[i].includes("stats.elevators = (stats.elevators || 0) + 1;")) { end = i; break; }
}
if (start < 0 || end < 0) throw new Error("markers not found");
const code = `              // 第67批：按 raven67854 T24 标准链重建 L4D2 电梯
              const _en = \`elevator_\${_eid}\`;
              doc.brushEntity("func_elevator", {
                targetname: _en,
                top: \`\${r2(_ecx)} \${r2(_ecy)} \${r2(_ezTop)}\`,
                bottom: \`\${r2(_ecx)} \${r2(_ecy)} \${r2(_ez0)}\`,
                speed: "33", acceleration: "33",
              }, [_ecx - 64, _ecy - 64, _ez0, _ecx + 64, _ecy + 64, _ez0 + 16], "metal/metalwall001a");
              doc.entity("info_elevator_floor", { targetname: \`\${_en}_bottom\`, origin: \`\${r2(_ecx)} \${r2(_ecy)} \${r2(_ez0 - 16)}\`, angles: "0 0 0" });
              doc.entity("info_elevator_floor", { targetname: \`\${_en}_top\`, origin: \`\${r2(_ecx)} \${r2(_ecy)} \${r2(_ezTop + 16)}\`, angles: "0 0 0" });
              doc.entity("nav_mark_walkable", { origin: \`\${r2(_ecx)} \${r2(_ecy)} \${r2(_ez0 + 2)}\` });
              doc.entity("nav_mark_walkable", { origin: \`\${r2(_ecx)} \${r2(_ecy)} \${r2(_ezTop + 2)}\` });
              // 护栏（parent 电梯）
              for (const [_rx0, _ry0, _rx1, _ry1] of [[_ecx-64,_ecy-64,_ecx-56,_ecy+64],[_ecx+56,_ecy-64,_ecx+64,_ecy+64],[_ecx-64,_ecy-64,_ecx+64,_ecy-56],[_ecx-64,_ecy+56,_ecx+64,_ecy+64]]) {
                doc.brushEntity("func_brush", { parentname: _en }, [_rx0, _ry0, _ez0 + 16, _rx1, _ry1, _ez0 + 64], "metal/metalwall001a");
              }
              // trigger_push 防挤压，parent 电梯
              doc.brushEntity("trigger_push", { targetname: \`\${_en}_push\`, parentname: _en, pushdir: "0 0 1", speed: "700", spawnflags: "1" }, [_ecx - 64, _ecy - 64, _ez0 + 16, _ecx + 64, _ecy + 64, _ezTop], "TOOLS/TOOLSNODRAW");
              // 两个按钮（parent 电梯），各自触发中继
              doc.brushEntity("func_button", { targetname: \`\${_en}_btn_top\`, parentname: _en, wait: "1", speed: "5", lip: "0" }, [_ecx - 12, _ecy - 76, _ez0 + 48, _ecx + 12, _ecy - 64, _ez0 + 80], "models/props_buildables/buildable_button_red", [["OnPressed", \`\${_en}_control_top\`, "Trigger", "", "0", "-1"]]);
              doc.brushEntity("func_button", { targetname: \`\${_en}_btn_bottom\`, parentname: _en, wait: "1", speed: "5", lip: "0" }, [_ecx - 12, _ecy - 76, _ez0 + 8, _ecx + 12, _ecy - 64, _ez0 + 40], "models/props_buildables/buildable_button_red", [["OnPressed", \`\${_en}_control_bottom\`, "Trigger", "", "0", "-1"]]);
              doc.entity("logic_relay", { targetname: \`\${_en}_control_top\` }, [["OnTrigger", _en, "MoveToFloor", \`\${_en}_top\`, "0", "-1"]]);
              doc.entity("logic_relay", { targetname: \`\${_en}_control_bottom\` }, [["OnTrigger", _en, "MoveToFloor", \`\${_en}_bottom\`, "0", "-1"]]);
              stats.elevators = (stats.elevators || 0) + 1;`;
const out = [...lines.slice(0, start), ...code.split("\n"), ...lines.slice(end + 1)];
writeFileSync(p, out.join("\n"), "utf8");
console.log("patched elevator block", start + 1, end + 1);
