// 用途：按实体边界扫描 skyscraper_c1/c2/c3 的全部实体。
// 第一步做全量 classname 计数，第二步只对关键类展开详情（位置 / 名字 / IO 连接）。
//
// 为什么要改（这是本文件的核心教训）：
//   旧版把「要统计的类型」写死在 CLS 数组里，而 info_landmark / trigger_once / prop_physics
//   这三类根本不在清单里 -> 输出里压根不出现 -> 被误读成「只有 1 个」「基本是 0」。
//   这是一种沉默失败：不报错、不告警，只是悄悄不输出。
//   现在改成「先扫全部 classname 计数」，任何类都不会被漏掉；需要深入看的类才列进 DETAIL。
//
// 安全约束：origin / targetname / connections 只在实体块内部取，绝不跨实体边界。
import { readFileSync } from "node:fs";

// 要扫的三张图（相对工作区根，运行时需先把当前目录切到工作区根）
const FILES = [
  "maps/campaign/skyscraper_c1.vmf",
  "maps/campaign/skyscraper_c2.vmf",
  "maps/campaign/skyscraper_c3.vmf",
];

// 需要展开详情的关键类。不在这个名单里的类照样会出现在「全部 classname」计数里，只是不展开。
const DETAIL = [
  "info_player_start",
  "info_survivor_position",
  "info_landmark",
  "info_zombie_spawn",
  "trigger_once",
  "trigger_multiple",
  "func_door_rotating",
  "func_door",
  "func_button",
  "prop_physics",
  "prop_door_rotating",
  "math_counter",
  "logic_relay",
  "logic_auto",
  "env_entity_maker",
  "point_template",
];

// 把 VMF 切成一个个 entity 块（按花括号配对，不跨实体）
function entities(text) {
  const lines = text.split(/\r?\n/);
  const out = [];
  for (let i = 0; i < lines.length; i++) {
    // 只认独占一行的 entity 关键字，避免把注释里的词也当实体
    if (lines[i].trim() !== "entity") continue;
    let d = 0;
    let k = i;
    const body = [];
    for (; k < lines.length; k++) {
      for (const ch of lines[k]) {
        if (ch === "{") d++;
        else if (ch === "}") d--;
      }
      body.push(lines[k]);
      // 深度回到 0 表示这个实体块闭合
      if (k > i && d <= 0) break;
    }
    i = k;
    out.push(body.join("\n"));
  }
  return out;
}

// 从单个实体块里取某个键的值（只在块内找，不越界）
function field(block, key) {
  const m = block.match(new RegExp(`"${key}"\\s+"([^"]*)"`));
  return m ? m[1] : null;
}

// 取出块里所有 IO 输出键（形如 OnStartTouch / OnTrigger / OnUse）及其目标
function outputs(block) {
  const res = [];
  const re = /"(On[^"]*)"\s+"([^"]*)"/g;
  let m;
  while ((m = re.exec(block)) !== null) res.push(`${m[1]} -> ${m[2]}`);
  return res;
}

for (const file of FILES) {
  let text;
  try {
    text = readFileSync(file, "utf8");
  } catch (e) {
    console.log(`\n=== ${file} 读取失败：${e.message}`);
    continue;
  }
  const ents = entities(text);
  console.log(`\n=== ${file}  实体块 ${ents.length} 个`);

  // 第一步：全量 classname 计数（这一层保证不漏任何类）
  const counts = new Map();
  for (const e of ents) {
    const cls = field(e, "classname");
    if (!cls) continue;
    counts.set(cls, (counts.get(cls) || 0) + 1);
  }
  console.log(`  --- 全部 classname（共 ${counts.size} 类）---`);
  const sorted = [...counts.entries()].sort((a, b) => b[1] - a[1]);
  for (const [cls, n] of sorted) console.log(`    ${String(n).padStart(4)}  ${cls}`);

  // 第二步：关键类逐个展开（名字 / 序号 / 坐标 / IO 连接）
  console.log(`  --- 关键类详情 ---`);
  for (const cls of DETAIL) {
    const hits = ents.filter((e) => field(e, "classname") === cls);
    if (hits.length === 0) continue;
    console.log(`  [${cls}] × ${hits.length}`);
    for (const h of hits) {
      const name = field(h, "SurvivorName") || field(h, "targetname") || "-";
      const order = field(h, "Order");
      const origin = field(h, "origin");
      const parts = [`name=${name}`];
      if (order !== null) parts.push(`Order=${order}`);
      parts.push(`origin=${origin === null ? "(无 origin)" : origin}`);
      const outs = outputs(h);
      if (outs.length) parts.push(`IO: ${outs.join(" | ")}`);
      console.log(`     ${parts.join("  ")}`);
    }
  }
}
