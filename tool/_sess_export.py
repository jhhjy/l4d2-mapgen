import os, json, io, zstandard, datetime, re

ROOT = r"C:\Users\<user>\.dsh\sessions\--C-Users-<user>-Documents-agent-workspace-default-workspace--"
OUTDIR = r"C:\Users\<user>\.dsh\ai-bridge\_sess_users"

os.makedirs(OUTDIR, exist_ok=True)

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
        return datetime.datetime.fromtimestamp(ms / 1000).strftime('%m-%d %H:%M')
    except Exception:
        return "?"

SECRET = re.compile(r'(rc-[A-Za-z0-9]{8,}|sk-[A-Za-z0-9]{8,}|tc-[A-Za-z0-9]{8,}|[A-Za-z0-9]{32,})')

summary_lines = []
for name in sorted(os.listdir(ROOT)):
    p = os.path.join(ROOT, name, "session.v4.jsonl.zstd")
    if not os.path.exists(p):
        continue
    try:
        recs = load(p)
    except Exception:
        continue
    meta = next((r for r in recs if r.get('type') == 'session'), {}) or {}
    title = ''
    for r in recs:
        if r.get('type') == 'session/title':
            title = (r.get('data') or {}).get('title', '')
            break
    out = []
    out.append(f"# {name}\n创建 {ts(meta.get('createdAt'))}  标题 {title}  origin={meta.get('origin')} parent={meta.get('parentSession')}\n")
    n = 0
    for r in recs:
        t = r.get('type')
        if t == 'user/message':
            data = r.get('data') or {}
            txt = []
            for c in (data.get('content') or []):
                if c.get('type') == 'text':
                    txt.append(c.get('text', ''))
            s = "\n".join(txt).strip()
            s = SECRET.sub('<SECRET-OMITTED>', s)
            n += 1
            out.append(f"[{ts(r.get('time'))}] U{n}: {s[:2500]}")
        elif t == 'compaction/summary':
            data = r.get('data') or {}
            s = ''
            for c in (data.get('summary') or []):
                if c.get('type') == 'text':
                    s += c.get('text', '')
            s = SECRET.sub('<SECRET-OMITTED>', s)
            out.append(f"\n## COMPACTION SUMMARY @{ts(r.get('time'))}\n{s[:12000]}\n")
            summary_lines.append(f"=== {name} ===\n{s[:12000]}\n")
    fn = os.path.join(OUTDIR, name + ".txt")
    with open(fn, 'w', encoding='utf-8') as f:
        f.write("\n".join(out))
    print(f"{name:40} users={n:5}  out={os.path.getsize(fn)//1024} KB")

with open(os.path.join(OUTDIR, "_all_summaries.md"), 'w', encoding='utf-8') as f:
    f.write("\n".join(summary_lines))
print("done")
