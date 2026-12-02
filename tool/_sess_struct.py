import sys, json, zstandard, io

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

if __name__ == '__main__':
    p = sys.argv[1]
    recs = load(p)
    print("records:", len(recs))
    keys = {}
    for r in recs:
        k = tuple(sorted(r.keys()))
        keys[k] = keys.get(k, 0) + 1
    for k, v in list(keys.items())[:8]:
        print(v, k)
    print("--- first 2 raw ---")
    for r in recs[:2]:
        print(json.dumps(r, ensure_ascii=False)[:600])
