import sqlite3, time
DB = "jobs.db"
def c():
    x = sqlite3.connect(DB); x.row_factory = sqlite3.Row; return x
def init():
    with c() as x:
        x.execute("""CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY, ext_id TEXT UNIQUE, source TEXT,
        company TEXT, title TEXT, location TEXT, url TEXT, description TEXT, posted TEXT, score REAL,
        matched TEXT, reason TEXT DEFAULT '', status TEXT DEFAULT 'new', first_seen REAL, updated REAL)""")
def insert(j):
    with c() as x:
        if x.execute("SELECT 1 FROM jobs WHERE lower(company)=? AND lower(title)=?", (j["company"].lower(), j["title"].lower())).fetchone():
            return 0
        t = time.time()
        return x.execute("INSERT OR IGNORE INTO jobs(ext_id,source,company,title,location,url,description,posted,score,matched,first_seen,updated) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
            (j["ext_id"], j["source"], j["company"], j["title"], j["location"], j["url"], j["description"], j["posted"], j["score"], ", ".join(j["matched"]), t, t)).rowcount
def rows(status=None, min_score=0):
    q, a = "SELECT id,source,company,title,location,url,posted,score,matched,reason,status,first_seen FROM jobs WHERE score>=?", [min_score]
    if status: q += " AND status=?"; a.append(status)
    with c() as x: return [dict(r) for r in x.execute(q + " ORDER BY score DESC, first_seen DESC LIMIT 500", a)]
def get(i):
    with c() as x:
        r = x.execute("SELECT * FROM jobs WHERE id=?", (i,)).fetchone()
    return dict(r) if r else None
def set_status(i, s):
    with c() as x: x.execute("UPDATE jobs SET status=?, updated=? WHERE id=?", (s, time.time(), i))
def rescore(ext_id, score, reason):
    with c() as x: x.execute("UPDATE jobs SET score=?, reason=? WHERE ext_id=?", (score, reason, ext_id))
def applied_today():
    mid = time.time() - time.time() % 86400
    with c() as x: return x.execute("SELECT COUNT(*) FROM jobs WHERE status='applied' AND updated>=?", (mid,)).fetchone()[0]
