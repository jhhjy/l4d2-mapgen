const fs = require("fs");
const p = "tool/coord2map.mjs";
let t = fs.readFileSync(p, "utf8");
const old = [
  "  if (wx.ground) {",
  "    // 雪天：地面/草地/道路都覆盖积雪材质（用户要求\"雪天地面要有积雪\"）",
  "    if (args[\"material-ground\"] === undefined) opt.materialGround = wx.ground;",
  "    if (args[\"material-grass\"] === undefined) opt.materialGrass = wx.ground;",
  "    if (args[\"material-road\"] === undefined) opt.materialRoad = wx.ground;",
  "    if (args[\"material-yard\"] === undefined) opt.materialYard = wx.ground;",
  "    if (args[\"material-grass\"] === undefined) opt.materialTerrain = wx.ground;",
  "  }",
].join("\n");
if (!t.includes(old)) { console.log("anchor missing"); process.exit(1); }

const neu = [
  "  if (wx.ground) {",
  "    // 雪天：地面/草地/道路覆盖积雪材质。它是自定义材质，没装进游戏就是红黑格（用户报\"地为什么是红的\"）",
  "    const snowMtl = join(opt.game, \"left4dead2\", \"materials\", wx.ground + \".vmt\");",
  "    const snowReady = existsSync(snowMtl);",
  "    const groundMtl = snowReady ? wx.ground : \"nature/dirt_ext_01\";",
  "    if (!snowReady) {",
  "      log(`⚠ 积雪材质 ${wx.ground} 未装进游戏（会显示红黑格），本次改用自带材质 ${groundMtl}`);",
  "      log(\"   → 修复：GUI 点「装材质到游戏」，或把 tool/generated/materials/coord2map 复制到 left4dead2/materials/\");",
  "    }",
  "    if (args[\"material-ground\"] === undefined) opt.materialGround = groundMtl;",
  "    if (args[\"material-grass\"] === undefined) opt.materialGrass = groundMtl;",
  "    if (args[\"material-road\"] === undefined) opt.materialRoad = groundMtl;",
  "    if (args[\"material-yard\"] === undefined) opt.materialYard = groundMtl;",
  "    if (args[\"material-grass\"] === undefined) opt.materialTerrain = groundMtl;",
  "  }",
].join("\n");

t = t.replace(old, neu);
fs.writeFileSync(p, t);
console.log("snow fallback added");
