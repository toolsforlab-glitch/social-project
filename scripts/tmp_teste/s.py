import json, os, urllib.request, urllib.error
req = urllib.request.Request("https://api.anthropic.com/v1/messages", method="POST",
    data=json.dumps({"model": "claude-haiku-5-5", "max_tokens": 5, "messages": [{"role": "user", "content": "Responda só: ok"}]}).encode(),
    headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01", "content-type": "application/json"})
try:
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.load(r); print("HTTP", r.status, "resposta:", d["content"][0]["text"], "uso:", d.get("usage"))
except urllib.error.HTTPError as e:
    print("HTTP", e.code, e.read().decode()[:400])
