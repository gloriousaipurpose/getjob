import subprocess, sys, threading, time
from fastapi import FastAPI
from fastapi.responses import FileResponse
import db, pipeline, scoring
app = FastAPI()
def loop():
    c = pipeline.cfg()["schedule"]; pipeline.STATE["next"] = time.time() + (0 if c["run_on_start"] else c["every_hours"] * 3600)
    while True:
        c = pipeline.cfg()["schedule"]
        if c["enabled"] and time.time() >= pipeline.STATE["next"]:
            pipeline.STATE["next"] = time.time() + c["every_hours"] * 3600; pipeline.run_cycle()
        time.sleep(20)
@app.on_event("startup")
def start(): db.init(); threading.Thread(target=loop, daemon=True).start()
@app.get("/")
def index(): return FileResponse("web/index.html", headers={"Cache-Control": "no-store"})
@app.get("/api/state")
def state(): return pipeline.STATE
@app.get("/api/jobs")
def jobs(status: str = "", min_score: int = 0): return db.rows(status or None, min_score)
@app.post("/api/run")
def run():
    threading.Thread(target=pipeline.run_cycle, daemon=True).start(); return {"ok": True}
@app.post("/api/jobs/{i}/status/{s}")
def set_status(i: int, s: str): db.set_status(i, s); return {"ok": True}
@app.post("/api/jobs/{i}/prepare")
def prepare(i: int):
    job = db.get(i)
    if not job or scoring.is_blocked_company(job, pipeline.cfg()):
        return {"ok": False, "error": "Blocked company"}
    subprocess.Popen([sys.executable, "apply.py", str(i)]); return {"ok": True}
