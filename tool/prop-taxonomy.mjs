import { readFileSync, readdirSync, writeFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";

const dir = "reports/decompiled";
const files = readdirSync(dir).filter((f) => f.endsWith(".vmf"));
const counts = new Map();
const mapsByModel = new Map();
const classes = new Map();

function entitiesOf(text) {
  const out = [];
  let d = 0, start = -1;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (ch === "{") { if (d === 0) start = i; d++; }
    else if (ch === "}") { d--; if (d === 0 && start >= 0) { out.push(text.slice(start + 1, i)); start = -1; } }
  }
  return out;
}

for (const f of files) {
  const text = readFileSync(join(dir, f), "utf8");
  for (const e of entitiesOf(text)) {
    const cls = (e.match(/"classname"\s+"([^"]+)"/) || [])[1];
    if (!cls || !/^prop_/.test(cls)) continue;
    const model = (e.match(/"model"\s+"([^"]+)"/) || [])[1];
    if (!model || !/^models\//i.test(model)) continue;
    counts.set(model, (counts.get(model) || 0) + 1);
    if (!mapsByModel.has(model)) mapsByModel.set(model, new Set());
    mapsByModel.get(model).add(f.replace(/\.vmf$/, ""));
    classes.set(cls, (classes.get(cls) || 0) + 1);
  }
}

function tag(model) {
  const n = model.toLowerCase();
  const has = (...a) => a.some((k) => n.includes(k));
  if (has("bed", "mattress")) return { cat: "bed", room: "卧室", place: "靠墙、床头留 48u 通道；床头柜在两侧" };
  if (has("nightstand", "endtable", "bedside", "dresser", "wardrobe", "closet")) return { cat: "bedroom-storage", room: "卧室", place: "床侧/墙边；床头柜上必配台灯" };
  if (has("lamp", "light", "candl", "lantern")) return { cat: "light", room: "卧室/客厅/走廊", place: "床头柜台面、书桌、走廊壁灯" };
  if (has("sofa", "couch", "armchair", "loveseat")) return { cat: "seating", room: "客厅", place: "靠墙、面向茶几/电视" };
  if (has("chair", "stool", "bench", "seat")) return { cat: "chair", room: "餐厅/客厅/办公室", place: "桌边/柜台前/墙边" };
  if (has("table", "desk", "counter", "island", "workbench")) return { cat: "table", room: "餐厅/办公室/厨房", place: "房间中心或靠墙，四周留通道" };
  if (has("cabinet", "shelf", "bookcase", "rack", "drawer", "cupboard")) return { cat: "storage", room: "客厅/办公室/厨房", place: "靠墙，开口朝房间" };
  if (has("fridge", "freezer", "stove", "oven", "microwave", "dishwasher", "kitchen")) return { cat: "kitchen", room: "厨房", place: "沿墙成排，与操作台相邻" };
  if (has("sink", "toilet", "shower", "bath", "urinal", "mirror")) return { cat: "bathroom", room: "卫生间", place: "靠墙，镜/皂液器在洗手台上方" };
  if (has("tv", "monitor", "computer", "pc", "radio", "phone", "console")) return { cat: "electronics", room: "客厅/办公室", place: "电视靠墙、屏幕朝向沙发/床；电脑在桌上" };
  if (has("cash", "register", "vending", "atm", "fridge_display", "display", "shelf_retail")) return { cat: "retail", room: "商店/大堂", place: "靠墙或柜台后，面向顾客通道" };
  if (has("barrel", "crate", "pallet", "forklift", "pipe", "valve", "generator", "compressor", "machinery", "industrial")) return { cat: "industrial", room: "工业区/仓库", place: "靠墙成组，留叉车通道" };
  if (has("car", "van", "truck", "bus", "ambulance", "police", "vehicle", "tire")) return { cat: "vehicle", room: "街道/停车场", place: "平行路边，轮胎贴地，留 160u 通行带" };
  if (has("tree", "bush", "fern", "plant", "grass", "flower", "foliage", "rock")) return { cat: "nature", room: "室外/中庭", place: "绿地/花坛，离建筑 40u，根部贴地" };
  if (has("street", "lamp_post", "traffic", "sign", "hydrant", "bench", "trash", "dumpster", "busstop", "mailbox")) return { cat: "street", room: "街道", place: "人行道边缘，不挡门/路口" };
  if (has("door", "gate", "window", "frame")) return { cat: "building", room: "建筑", place: "门洞/窗洞，闭合贴洞" };
  if (has("debris", "rubble", "trash", "garbage", "cardboard", "paper", "bottle", "can")) return { cat: "debris", room: "灾变区", place: "墙角/路边成堆，不挡主通道" };
  return { cat: "misc", room: "未分类", place: "待人工标注" };
}

const rows = [...counts.entries()].map(([model, count]) => ({ model, count, maps: mapsByModel.get(model).size, ...tag(model) })).sort((a, b) => b.count - a.count);
const byCat = {};
for (const r of rows) {
  byCat[r.cat] ||= { count: 0, models: 0, rooms: new Set(), list: [] };
  byCat[r.cat].count += r.count;
  byCat[r.cat].models++;
  byCat[r.cat].rooms.add(r.room);
  byCat[r.cat].list.push(r);
}
const out = { totalModels: rows.length, totalProps: rows.reduce((a, r) => a + r.count, 0), classes: Object.fromEntries(classes), categories: {}, rows };
for (const [k, v] of Object.entries(byCat)) out.categories[k] = { count: v.count, models: v.models, rooms: [...v.rooms] };
mkdirSync("reports", { recursive: true });
writeFileSync("reports/prop-taxonomy.json", JSON.stringify(out, null, 2));

const md = ["# L4D2 官方图道具标签库（按现实用途）", "", `- 地图：${files.length} 张`, `- 唯一模型：${rows.length}`, `- 实体总数：${out.totalProps}`, "", "## 分类汇总", "", "| 类别 | 实体数 | 模型数 | 典型房间 |", "|---|---|---|---|"];
for (const [k, v] of Object.entries(byCat)) md.push(`| ${k} | ${v.count} | ${v.models} | ${[...v.rooms].join(" / ")} |`);
md.push("", "## 高频模型（前 120）", "", "| 模型 | 次数 | 地图数 | 类别 | 房间 | 摆放规则 |", "|---|---|---|---|---|---|");
for (const r of rows.slice(0, 120)) md.push(`| \`${r.model}\` | ${r.count} | ${r.maps} | ${r.cat} | ${r.room} | ${r.place} |`);
md.push("", "## 现实用途配对规则（家具摆设）", "", "| 主物件 | 必须/常见搭配 | 摆放关系 |", "|---|---|---|", "| 床 bed | 床头柜、台灯、衣柜 | 床靠墙；床头柜贴床头两侧，台灯在柜面上 |", "| 沙发 sofa | 茶几、电视、落地灯 | 沙发靠墙/面向电视，茶几在中间 |", "| 餐桌 table | 餐椅 2~6 把、吊灯 | 椅子围桌，留 48u 通道 |", "| 书桌 desk | 办公椅、台灯、电脑/文件 | 桌靠墙或居中，椅在桌前 |", "| 厨房台面 counter | 冰箱、炉灶、微波炉、吊柜 | 沿墙成排，操作台连续 |", "| 洗手台 sink | 镜子、皂液器、垃圾桶 | 镜在上方，垃圾桶在侧 |", "| 货架 shelf | 收银台、商品、价签 | 货架靠墙/成排，收银台在出口 |", "| 路灯 streetlight | 路缘石、人行道、电线杆 | 沿人行道 12~18m 一盏 |", "| 车辆 vehicle | 路缘石、停车位、路灯 | 平行路边，轮胎贴地，留 160u 通行带 |", "| 树 tree | 灌木、草地、长椅 | 绿地内成组，离建筑≥40u |");
writeFileSync("reports/prop-taxonomy.md", md.join("\n"), "utf8");
console.log("models", rows.length, "props", out.totalProps, "categories", Object.keys(byCat).length);
console.log("top:", rows.slice(0, 10).map((r) => r.model + ":" + r.count).join("\n"));

