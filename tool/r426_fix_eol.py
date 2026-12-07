# -*- coding: utf-8 -*-
# R426：把 plan 追加段的单 LF 统一成 CRLF（旧内容原本就是纯 CRLF，全量归一不改变旧内容）
p = r'C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r88_autopilot_plan.md'
raw = open(p, 'rb').read()
t = raw.decode('utf-8')
n_before_lone = t.count('\n') - t.count('\r\n')
t2 = t.replace('\r\n', '\n').replace('\n', '\r\n')
open(p, 'wb').write(t2.encode('utf-8'))
print('LONE_LF_BEFORE=', n_before_lone, ' BYTES=', len(t2.encode('utf-8')))
