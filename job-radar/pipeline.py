import subprocess, sys, threading, time, yaml
import db, notify, scoring, sources
STATE = {"running": False, "last": None, "next": None, "new": 0}
LOCK = threading.Lock()
def cfg(): return yaml.safe_load(open("config.yaml"))
def feeds(c):
    s = c["sources"]
    for t in s.get("greenhouse", []): yield "greenhouse", t, sources.greenhouse
    for t in s.get("lever", []): yield "lever", t, sources.lever
    for t in s.get("ashby", []): yield "ashby", t, sources.ashby
    if s.get("remotive"):
        for q in c["search"]["queries"]: yield "remotive", q, sources.remotive
    if s.get("remoteok"): yield "remoteok", "", sources.remoteok
    if s.get("jobspy"):
        for q in c["search"]["queries"]: yield "jobspy", q, lambda q, loc=c["profile"]["location"]: sources.jobspy(q, loc)
def run_cycle():
    if not LOCK.acquire(blocking=False): return
    try:
        STATE["running"] = True; c = cfg(); new = []
        for name, arg, fn in feeds(c):
            try:
                for j in fn(arg):
                    r = scoring.score(j, c)
                    if r and r[0] >= c["search"]["min_score"]:
                        j["score"], j["matched"] = r
                        if db.insert(j): new.append(j)
            except Exception as e: print(f"[warn] {name} {arg}: {e}")
        new.sort(key=lambda j: -j["score"])
        for j in new[:c["llm"].get("max_per_run", 15)]:
            r = scoring.llm_rate(j, c)
            if r: j["score"], j["reason"] = round((j["score"] + r[0]) / 2), r[1]; db.rescore(j["ext_id"], j["score"], r[1])
        top = sorted([j for j in new if j["score"] >= c["telegram"]["min_score"]], key=lambda j: -j["score"])[:8]
        if top:
            try: notify.send(c, f"{len(new)} new jobs. Best fits:\n\n" + "\n\n".join(f"{j['score']} | {j['title']} @ {j['company']} ({j['location'][:30]})\n{j.get('reason', '')}\n{j['url']}" for j in top))
            except Exception as e: print("[telegram]", e)
        a = c["apply"]
        if a["auto_submit"]:
            room = a["daily_cap"] - db.applied_today()
            for r in [r for r in db.rows("new", a["auto_min_score"]) if r["source"] in ("greenhouse", "lever", "ashby") and not scoring.is_blocked_company(r, c)][:max(room, 0)]:
                subprocess.run([sys.executable, "apply.py", str(r["id"]), "--submit", "--headless"])
        STATE["new"] = len(new); print(f"[cycle] {len(new)} new jobs")
    finally:
        STATE.update(running=False, last=time.time()); LOCK.release()
