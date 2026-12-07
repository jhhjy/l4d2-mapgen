# -*- coding: utf-8 -*-
import io
P = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r88_autopilot_state.md'
R422 = ('- 上一轮摘要：R422 **M2-10 核实结案 + M2-13 街面补证**：wheat c1 不是空城——`buildings:[]` 只是 OSM 足迹为空；'
        'VMF 850 solids / 250 prop_static / barn_red 20 面 / composite001 40 面 / farm_silo 4，探针定位 2 红谷仓 + 2 农舍；'
        '实拍 `r422_wheat_c1_barn_wide.png`（1,882,152 B）可见红谷仓 + 白饰边 + 筒仓 + 麦田，**不改码结案**。'
        'highrise 三关街面转角 6 张（5 张可用），曝光裁剪 22.80%–55.03%、亮度 172.8–199.7 → 新批 **M2-14 过曝压制**（只动 highrise，tone-max 1.6 样板 c1）。')
b = open(P,'rb').read().decode('utf-8')
lines = b.split('\r\n')
i = next(k for k,v in enumerate(lines) if v.startswith('- 最新轮次：R423'))
assert lines[i+1].startswith('- 上两轮摘要：'), lines[i+1][:40]
lines.insert(i+1, R422)
open(P,'wb').write('\r\n'.join(lines).encode('utf-8'))
print('state bytes', len(open(P,'rb').read()), 'lines', len(lines))
