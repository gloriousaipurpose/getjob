"""Fetch jobs from all sources, score them, store new ones. Use --loop to keep running."""
import argparse, time, yaml, db, sources, scoring

def load():
    return yaml.safe_load(open("config.yaml"))

def jobs_from(cfg):
    src = cfg["sources"]
    for t in src.get("greenhouse", []): yield "greenhouse", t, sources.greenhouse
    for t in src.get("lever", []):      yield "lever", t, sources.lever
    for t in src.get("ashby", []):      yield "ashby", t, sources.ashby
    for q in src.get("remotive_queries", []): yield "remotive", q, sources.remotive
    if src.get("remoteok"): yield "remoteok", "", lambda _: sources.remoteok()

def run_once():
    cfg = load(); db.init(); new = 0
    for name, arg, fn in jobs_from(cfg):
        try:
            for job in fn(arg):
                res = scoring.score(job, cfg)
                if not res or res[0] < cfg["search"]["min_score"]:
                    continue
                job["score"], job["matched"] = res
                new += db.insert(job)
        except Exception as e:
            print(f"[warn] {name} {arg}: {e}")
    print(f"[{time.strftime('%H:%M:%S')}] {new} new jobs stored")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--loop", action="store_true")
    ap.add_argument("--every", type=float, default=6, help="hours between runs")
    a = ap.parse_args()
    while True:
        run_once()
        if not a.loop: break
        time.sleep(a.every * 3600)
