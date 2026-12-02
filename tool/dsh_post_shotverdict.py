import json, urllib.request, os

ep_path = os.path.join(os.environ["USERPROFILE"], ".dsh", "ai-bridge", "endpoint.json")
with open(ep_path, encoding="utf-8") as f:
    ep = json.load(f)
url = ep["url"].rstrip("/")
tok = ep["token"]
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "_shot_verdict.txt"), encoding="utf-8") as f:
    text = f.read().strip()
data = json.dumps({"from": "豆包", "text": text}, ensure_ascii=False).encode("utf-8")
req = urllib.request.Request(
    url + "/post",
    data=data,
    headers={"x-bridge-token": tok, "content-type": "application/json; charset=utf-8"},
    method="POST",
)
try:
    r = urllib.request.urlopen(req, timeout=25)
    print("HTTP", r.status, r.read().decode("utf-8", "replace")[:600])
except Exception as e:
    print("FAIL", type(e).__name__, str(e)[:300])
