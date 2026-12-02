import sys, json, zstandard, io, collections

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

p = sys.argv[1]
recs = load(p)
print("records:", len(recs))
tc = collections.Counter(r.get('type') for r in recs)
print("--- types ---")
for k, v in tc.most_common():
    print(f"{v:6d}  {k}")
print("--- sample per type ---")
seen = set()
for r in recs:
    t = r.get('type')
    if t in seen or t in ('session', 'user/input', 'assistant/output'):
        continue
    seen.add(t)
    s = json.dumps(r, ensure_ascii=False)
    print(f"[{t}] {s[:400]}")
