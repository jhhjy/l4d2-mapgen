import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/coord2map.mjs";
let s = readFileSync(p, "utf8");
const old = `          try {
            cpSync(finalVpk, join(addons, \`\${opt.name}.vpk\`), { force: true });
            console.log(\`✅ 已放进游戏 addons：\${join(addons, \`\${opt.name}.vpk\`)}\`);
            console.log(\`   进游戏：附加战役 列表可直接进入，或控制台 map \${opt.name}\`);
          } catch (e2) {
            // 受控文件夹访问 / 权限不足时，别让整次生成失败：包已经在 maps/ 里了
            console.log(\`⚠ 放不进游戏 addons（\${e2.code || e2.message}），包保留在：\${finalVpk}\`);
            console.log("   → 手动把该 .vpk 拖进 left4dead2\\\\addons\\\\ 即可");
          }`;
const neu = `          const target = join(addons, \`\${opt.name}.vpk\`);
          const tmp = target + ".tmp";
          let ok = false, lastErr = null;
          for (let attempt = 0; attempt < 5 && !ok; attempt++) {
            try {
              copyFileSync(finalVpk, tmp);
              try { renameSync(tmp, target); } catch {
                try { rmSync(target, { force: true }); } catch {}
                renameSync(tmp, target);
              }
              ok = true;
            } catch (e2) {
              lastErr = e2;
              try { rmSync(tmp, { force: true }); } catch {}
              execFileSync(process.execPath, ["-e", "setTimeout(()=>{},400)"]);
            }
          }
          if (ok) {
            console.log(\`✅ 已自动放进游戏 addons：\${target}\`);
            console.log(\`   进游戏：附加战役 列表可直接进入，或控制台 map \${opt.name}\`);
          } else {
            console.log(\`⚠ 放不进游戏 addons（\${lastErr?.code || lastErr?.message}），包保留在：\${finalVpk}\`);
            console.log("   → 多半是游戏正在运行占用了旧 VPK；关闭游戏后重跑，或手动拖进 addons");
          }`;
if (!s.includes("已自动放进游戏 addons")) {
  if (!s.includes(old)) throw new Error("install block marker missing");
  s = s.replace(old, neu);
  writeFileSync(p, s, "utf8");
  console.log("robust addon install patched");
} else console.log("exists");
