import requests
def _url(t, m): return f"https://api.telegram.org/bot{t['token']}/{m}"
def chat_id(t):
    if t.get("chat_id"): return t["chat_id"]
    ups = requests.get(_url(t, "getUpdates"), timeout=20).json().get("result", [])
    for u in reversed(ups):
        if "message" in u: return u["message"]["chat"]["id"]
def send(cfg, text):
    t = cfg["telegram"]
    if not t.get("token"): return False
    cid = chat_id(t)
    if not cid: print("[telegram] open your bot in Telegram and press Start once"); return False
    requests.post(_url(t, "sendMessage"), json={"chat_id": cid, "text": text, "disable_web_page_preview": True}, timeout=20); return True
