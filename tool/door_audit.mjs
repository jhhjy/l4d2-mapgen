// tool/door_audit.mjs —— 审计 15 张国图 VMF 里的门实体：总数 / 已有 targetname 的数量
//
// 为什么要这个审计（R353 起因）：
//   运行时脚本 urban_random.nut 通过「先起名再 EntFire」锁门。起名只发生在门没有名字时
//   （见 tool/lib/vscript.mjs 的 FireInput），所以「有多少门本来就有名字」直接决定：
//     1) 会不会覆盖地图自带的 targetname（覆盖 = 可能打断地图自己的 output 链路）；
//     2) 有多少门能被随机事件层真正碰到。
//   R353 实测结论：15 图共 101 扇门，其中 maze 的 41 扇全部自带名字（但 maze 没有脚本层），
//   其余 60 扇无名 → 由 FireInput 起名。运行时 doors= 与 VMF 统计逐张相等（wheat_c2 23=23、
//   island_c1 1=1、highrise_c3 1=1），说明这组 classname 在运行时确实可枚举。
//
// 用法：node tool/door_audit.mjs [生成根目录，默认 D:\L4D2_Work\ALL15_gen]
// 说明：VMF 是 KeyValues 文本，实体块在顶层 world 内位于大括号深度 1，键也在深度 1；
//       这里按「行 + 大括号深度」扫，不用正则切块（嵌套 connections 块会把正则骗过去）。

import fs from "node:fs";
import path from "node:path";

const root = process.argv[2] || "D:/L4D2_Work/ALL15_gen";
const types = ["island", "wheat", "maze", "highrise", "metro"];
// 运行时脚本认的三类门（与 vscript.mjs 的 DOOR_CLASSES 必须保持一致）
const DOOR_CLASSES = ["prop_door_rotating", "func_door", "func_door_rotating"];

let grandDoors = 0;
let grandNamed = 0;

for (const t of types) {
  const dir = path.join(root, t);
  if (!fs.existsSync(dir)) continue;
  // 只看正式代次的 VMF（r337full / r340m1f），跳过 smoke2 之类的试验品
  const files = fs.readdirSync(dir).filter(
    (x) => x.endsWith(".vmf") && (x.includes("r337full") || x.includes("r340m1f")),
  );
  for (const f of files) {
    const txt = fs.readFileSync(path.join(dir, f), "utf8");
    let depth = 0;
    let cls = null;
    let named = false;
    let doors = 0;
    let namedCnt = 0;
    for (const raw of txt.split(/\r?\n/)) {
      const line = raw.trim();
      // 这些关键字行本身不是键值对，也不是大括号，直接跳过
      if (line === "world" || line === "entity" || line === "connections" || line === "solid") continue;
      if (line === "{") {
        depth++;
        continue;
      }
      if (line === "}") {
        // 深度 1 收口 = 一个实体块结束，此时统计它是不是门
        if (depth === 1 && cls && DOOR_CLASSES.includes(cls)) {
          doors++;
          if (named) namedCnt++;
        }
        depth--;
        if (depth === 0) {
          cls = null;
          named = false;
        }
        continue;
      }
      // 只读实体块直接挂在深度 1 上的键；深度 2 是 connections 之类子块内部，不参与
      if (depth === 1) {
        const m = line.match(/^"([^"]+)"\s+"([^"]*)"/);
        if (m) {
          if (m[1] === "classname") cls = m[2];
          else if (m[1] === "targetname" && m[2] !== "") named = true;
        }
      }
    }
    grandDoors += doors;
    grandNamed += namedCnt;
    console.log(`${f.replace(/\.vmf$/, "")}  doors=${doors}  已有名字=${namedCnt}`);
  }
}
console.log(`合计 doors=${grandDoors} 已有名字=${grandNamed} 无名(会被起名)=${grandDoors - grandNamed}`);
