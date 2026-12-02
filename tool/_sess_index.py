import os, json, io, zstandard, datetime

ROOT = r"C:\Users\<user>\.dsh\sessions\--C-Users-<user>-Documents-agent-workspace-default-workspace--"
OUT = r"C:\Users\<user>\.dsh\ai-bridge\dsh-sessions-index.md"

def load(path):
    with open(path, 'rb') as f:
        raw = f.read()
    d = zstandard.ZstdDecompressor()
    with d.stream_reader(io.BytesIO(raw)) as r:
        text = r.read().decode('utf-8', 'replace')
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out

def ts(ms):
    if not ms: return "?"
    try:
        return datetime.datetime.fromtimestamp(ms / 1000).strftime('%Y-%m-%d %H:%M')
    except Exception:
        return "?"

rows = []
for name in sorted(os.listdir(ROOT)):
    p = os.path.join(ROOT, name, "session.v4.jsonl.zstd")
    if not os.path.exists(p):
        continue
    try:
        recs = load(p)
    except Exception as e:
        rows.append((name, 0, '', 0, str(e)))
        continue
    meta = next((r for r in recs if r.get('type') == 'session'), {}) or {}
    title = ''
    for r in recs:
        if r.get('type') == 'session/title':
            title = (r.get('data') or {}).get('title', '')
            break
    users = []
    for r in recs:
        if r.get('type') == 'user/message':
            data = r.get('data') or {}
            txt = ''
            for c in (data.get('content') or []):
                if c.get('type') == 'text':
                    txt += c.get('text', '')
            users.append((r.get('time'), txt.strip()))
    rows.append((name, meta.get('createdAt'), title, len(users), meta.get('origin', ''), meta.get('parentSession', '') ))

lines = ["# DSH 会话索引", "", f"生成时间 {datetime.datetime.now():%Y-%m-%d %H:%M}", "",
         "| 会话目录 | 创建 | 标题 | 用户消息 | origin | 父会话 |", "|---|---|---|---|---|---|"]
for r in rows:
    if len(r) == 5:
        lines.append(f"| {r[0]} | — | (解压失败) {r[4]} | — | — | — |")
    else:
        lines.append(f"| {r[0]} | {ts(r[1])} | {r[2]} | {r[3]} | {r[4]} | {r[5]} |")

with open(OUT, 'w', encoding='utf-8') as f:
    f.write("\n".join(lines))

print(f"index -> {OUT}  sessions={len(rows)}")
for r in rows:
    if len(r) == 6:
        print(f"{r[0][:20]:22} {ts(r[1]):18} msgs={r[3]:4}  {r[2][:40]}")
