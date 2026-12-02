const fs = require("fs");
const p = "tool/MapGenApp.cs";
let t = fs.readFileSync(p, "utf8");
const anchor = "        void StartGenerate()";
if (t.includes("void RandomPlace()")) { console.log("already there"); process.exit(0); }
if (!t.includes(anchor)) { console.log("anchor missing"); process.exit(1); }

const method = `        void RandomPlace()
        {
            string[][] cities = new string[][] {
                new string[]{"chongqing","29.5630","106.5516"},
                new string[]{"guilin","25.2736","110.2900"},
                new string[]{"lijiang","26.8721","100.2299"},
                new string[]{"qingdao","36.0671","120.3826"},
                new string[]{"xiamen","24.4798","118.0894"},
                new string[]{"lhasa","29.6520","91.1721"},
                new string[]{"xian","34.3416","108.9398"},
                new string[]{"chengdu","30.5728","104.0668"},
                new string[]{"hangzhou","30.2741","120.1551"},
                new string[]{"harbin","45.8038","126.5350"},
                new string[]{"kunming","25.0389","102.7183"},
                new string[]{"sanya","18.2528","109.5119"},
            };
            var rnd = new Random();
            var c = cities[rnd.Next(cities.Length)];
            txtLat.Text = c[1];
            txtLon.Text = c[2];
            txtName.Text = c[0] + "_" + rnd.Next(1000, 9999);
            UpdateOutPath();
            Log("随机地点：" + c[0] + " (" + c[1] + ", " + c[2] + ")");
        }

${anchor}`;
t = t.replace(anchor, method);
fs.writeFileSync(p, t);
console.log("method inserted");
