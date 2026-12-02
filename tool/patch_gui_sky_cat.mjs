import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/MapGenApp.cs";
let s = readFileSync(p, "utf8");
if (!s.includes("cmbSkyCat")) {
  s = s.replace("ComboBox cmbTime, cmbWeather;", "ComboBox cmbTime, cmbWeather, cmbSkyCat;");
  s = s.replace(
    'grpLayer.Controls.Add(cmbTexSize);',
    `grpLayer.Controls.Add(cmbTexSize);
            cmbSkyCat = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList, Location = new Point(12, 100), Size = new Size(170, 24) };
            cmbSkyCat.Items.AddRange(new object[] { "天空盒自动分类", "上午", "中午", "傍晚", "晚上", "其他" });
            cmbSkyCat.SelectedIndex = 0;
            grpLayer.Controls.Add(cmbSkyCat);`
  );
  s = s.replace(
    'sb.Append(" --weather " + WeatherId(cmbWeather.SelectedItem as string));',
    'sb.Append(" --weather " + WeatherId(cmbWeather.SelectedItem as string));\n            sb.Append(" --sky-category " + SkyCatId(cmbSkyCat.SelectedItem as string));'
  );
  s = s.replace(
    "static string WeatherId(string s)",
    `static string SkyCatId(string s)
        {
            switch (s)
            {
                case "上午": return "morning";
                case "中午": return "noon";
                case "傍晚": return "evening";
                case "晚上": return "night";
                case "其他": return "other";
                default: return "auto";
            }
        }
        static string WeatherId(string s)`
  );
  writeFileSync(p, s, "utf8");
  console.log("gui sky category added");
} else console.log("exists");
