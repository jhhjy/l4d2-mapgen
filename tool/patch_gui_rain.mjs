import { readFileSync, writeFileSync } from "node:fs";
const p = "tool/MapGenApp.cs";
let s = readFileSync(p, "utf8");

if (!s.includes("trkRain")) {
  s = s.replace("ComboBox cmbTime, cmbWeather;", "ComboBox cmbTime, cmbWeather;\n        TrackBar trkRain;\n        Label lblRain;");
  s = s.replace(
    'grpArea.Controls.Add(L("提示：最大边长自动限制 520 m，防止地图过大", 12, 120, 318));',
    `grpArea.Controls.Add(L("提示：最大边长自动限制 520 m，防止地图过大", 12, 120, 318));
            grpArea.Controls.Add(L("雨量", 12, 144, 48));
            trkRain = new TrackBar { Minimum = 0, Maximum = 200, Value = 100, TickFrequency = 25, Location = new Point(58, 138), Size = new Size(190, 32) };
            lblRain = L("100%", 252, 144, 46);
            trkRain.Scroll += (s2, e2) => { lblRain.Text = trkRain.Value + "%"; };
            grpArea.Controls.Add(trkRain);
            grpArea.Controls.Add(lblRain);`
  );
  s = s.replace(
    'sb.Append(" --time-of-day " + TimeId(cmbTime.SelectedItem as string));',
    'sb.Append(" --time-of-day " + TimeId(cmbTime.SelectedItem as string));\n            sb.Append(" --rain-scale " + ((double)trkRain.Value / 100.0).ToString("0.00", System.Globalization.CultureInfo.InvariantCulture));'
  );
  writeFileSync(p, s, "utf8");
  console.log("gui rain slider added");
} else console.log("exists");
