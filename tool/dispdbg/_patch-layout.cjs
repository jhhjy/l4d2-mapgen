const fs = require("fs");
const p = "tool/MapGenApp.cs";
let t = fs.readFileSync(p, "utf8");
let n = 0;
const rep = (a, b) => { if (t.includes(a)) { t = t.split(a).join(b); n++; } else console.log("miss:", a.slice(0, 60)); };

// ① 区域：标签加宽 + 控件右移，避免 DPI 缩放下"纬度→纬"
rep('grpArea.Controls.Add(L("纬度", 14, 26, 40));', 'grpArea.Controls.Add(L("纬度", 12, 26, 52));');
rep('txtLat = T("22.8170", 56, 24, 110);', 'txtLat = T("22.8170", 68, 24, 100);');
rep('grpArea.Controls.Add(L("经度", 178, 26, 40));', 'grpArea.Controls.Add(L("经度", 172, 26, 52));');
rep('txtLon = T("108.3665", 220, 24, 100);', 'txtLon = T("108.3665", 226, 24, 108);');
rep('grpArea.Controls.Add(L("半径/米", 12, 58, 70));', 'grpArea.Controls.Add(L("半径/米", 12, 58, 80));');
rep('Location = new Point(78, 56), Size = new Size(80, 24) };', 'Location = new Point(94, 56), Size = new Size(74, 24) };');
rep('grpArea.Controls.Add(L("格/米", 180, 58, 54));', 'grpArea.Controls.Add(L("格/米", 176, 58, 58));');
rep('Location = new Point(224, 56), Size = new Size(60, 24) };', 'Location = new Point(236, 56), Size = new Size(60, 24) };');
rep('grpArea.Controls.Add(L("地图名", 12, 90, 70));', 'grpArea.Controls.Add(L("地图名", 12, 90, 92));');
rep('txtName = T("nanning_city", 78, 88, 240);', 'txtName = T("nanning_city", 106, 88, 218);');

// ② 图层：复选框与按钮右移
rep('chkLamps = C("路灯", 14, 50, 66, true); chkTerrain = C("真实地形(DEM)", 84, 50, 130, true);',
    'chkLamps = C("路灯", 12, 50, 76, true); chkTerrain = C("真实地形(DEM)", 92, 50, 140, true);');
rep('chkGenMat = C("程序化贴图", 14, 76, 110, true);', 'chkGenMat = C("程序化贴图", 12, 76, 124, true);');
rep('grpLayer.Controls.Add(L("贴图尺寸", 150, 76, 62));', 'grpLayer.Controls.Add(L("贴图尺寸", 146, 76, 70));');
rep('Location = new Point(216, 74), Size = new Size(70, 24) };', 'Location = new Point(220, 74), Size = new Size(78, 24) };');
rep('chkRoute = C("路线式布局(非矩形)", 14, 100, 150, true);', 'chkRoute = C("路线式布局(非矩形)", 12, 100, 172, true);');
rep('var btnRandom = new Button { Text = "🎲 随机地点", Location = new Point(178, 98), Size = new Size(140, 26), FlatStyle = FlatStyle.Flat };',
    'var btnRandom = new Button { Text = "🎲 随机地点", Location = new Point(190, 98), Size = new Size(134, 26), FlatStyle = FlatStyle.Flat };');

// ③ 输出：复选框与标签加宽
rep('chkCompile = C("编译 BSP", 14, 24, 96, true);', 'chkCompile = C("编译 BSP", 12, 24, 100, true);');
rep('chkPackage = C("打包 addon(.vpk)", 110, 24, 130, true);', 'chkPackage = C("打包 addon(.vpk)", 116, 24, 158, true);');
rep('chkInstall = C("装进游戏 addons", 14, 50, 130, true);', 'chkInstall = C("装进游戏 addons", 12, 50, 150, true);');
rep('grpOut.Controls.Add(L("时段", 12, 76, 46));', 'grpOut.Controls.Add(L("时段", 12, 76, 54));');
rep('Location = new Point(52, 74), Size = new Size(80, 24) };', 'Location = new Point(70, 74), Size = new Size(70, 24) };');
rep('grpOut.Controls.Add(L("天气", 146, 76, 46));', 'grpOut.Controls.Add(L("天气", 148, 76, 54));');
rep('Location = new Point(188, 74), Size = new Size(132, 24) };', 'Location = new Point(204, 74), Size = new Size(126, 24) };');
rep('grpOut.Controls.Add(L("输出目录", 14, 104, 58));', 'grpOut.Controls.Add(L("输出目录", 12, 104, 92));');
rep('txtOutDir = T(LoadOutDir(), 78, 102, 180);', 'txtOutDir = T(LoadOutDir(), 106, 102, 156);');

// 提示语也加宽一点
rep('grpArea.Controls.Add(L("提示：最大边长自动限制 520 m，防止地图过大", 14, 120, 310));',
    'grpArea.Controls.Add(L("提示：最大边长自动限制 520 m，防止地图过大", 12, 120, 318));');

fs.writeFileSync(p, t);
console.log("patched:", n);
