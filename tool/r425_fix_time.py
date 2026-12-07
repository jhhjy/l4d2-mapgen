# -*- coding: utf-8 -*-
import os
REP = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports'
fixes = {
    os.path.join(REP, 'r88_master_plan.md'): [
        ('### M2-15 进度（R425 全量，2026-12-05 22:50）', '### M2-15 进度（R425 全量，2026-12-05 22:44）'),
    ],
    os.path.join(REP, 'r88_autopilot_plan.md'): [
        ('## R425 收口（2026-12-05 22:05–22:51，46 分钟）', '## R425 收口（2026-12-05 22:05–22:44，39 分钟）'),
        ('R425 已用 46 分钟', 'R425 已用 39 分钟'),
        ('无法在本轮剩余 9 分钟内完成', '无法在本轮剩余 16 分钟内完成'),
    ],
    os.path.join(REP, 'r88_autopilot_state.md'): [
        ('R425（2026-12-05 22:05–22:51；', 'R425（2026-12-05 22:05–22:44；'),
    ],
}
for path, pairs in fixes.items():
    with open(path, 'rb') as f:
        text = f.read().decode('utf-8')
    for old, new in pairs:
        assert text.count(old) == 1, (path, old, text.count(old))
        text = text.replace(old, new)
    with open(path, 'wb') as f:
        f.write(text.encode('utf-8'))
    print('fixed', os.path.basename(path), os.path.getsize(path))
