import html, re, requests
H = {"User-Agent": "job-radar/1.0 (personal job search)"}
def _j(url, **kw):
    r = requests.get(url, headers=H, timeout=30, **kw); r.raise_for_status(); return r.json()
def clean(s):
    s = html.unescape(s or ""); s = re.sub(r"<[^>]+>", " ", s); return re.sub(r"\s+", " ", html.unescape(s)).strip()
def greenhouse(t):
    for j in _j(f"https://boards-api.greenhouse.io/v1/boards/{t}/jobs", params={"content": "true"}).get("jobs", []):
        yield dict(source="greenhouse", company=t, title=j["title"], location=(j.get("location") or {}).get("name", ""), url=j["absolute_url"], description=clean(j.get("content")), posted=j.get("updated_at", ""), ext_id=f"gh-{t}-{j['id']}")
def lever(t):
    for j in _j(f"https://api.lever.co/v0/postings/{t}", params={"mode": "json"}):
        yield dict(source="lever", company=t, title=j["text"], location=(j.get("categories") or {}).get("location", "") or "", url=j["hostedUrl"], description=j.get("descriptionPlain", ""), posted=str(j.get("createdAt", "")), ext_id=f"lv-{t}-{j['id']}")
def ashby(t):
    for j in _j(f"https://api.ashbyhq.com/posting-api/job-board/{t}").get("jobs", []):
        yield dict(source="ashby", company=t, title=j["title"], location=(j.get("location") or "") + (" remote" if j.get("isRemote") else ""), url=j.get("jobUrl") or j.get("applyUrl"), description=j.get("descriptionPlain", ""), posted=j.get("publishedAt", ""), ext_id=f"ab-{t}-{j['id']}")
def remotive(q):
    for j in _j("https://remotive.com/api/remote-jobs", params={"search": q}).get("jobs", []):
        yield dict(source="remotive", company=j["company_name"], title=j["title"], location="remote " + (j.get("candidate_required_location") or ""), url=j["url"], description=clean(j.get("description")), posted=j.get("publication_date", ""), ext_id=f"rm-{j['id']}")
def remoteok(_):  # RemoteOK terms: link back to remoteok.com as the source
    for j in _j("https://remoteok.com/api")[1:]:
        yield dict(source="remoteok", company=j.get("company", ""), title=j.get("position", ""), location="remote " + (j.get("location") or ""), url=j.get("url", ""), description=clean(j.get("description")) + " " + " ".join(j.get("tags", [])), posted=j.get("date", ""), ext_id=f"ro-{j.get('id')}")
def jobspy(q, location="Mumbai, India"):
    try: from jobspy import scrape_jobs
    except ImportError: return
    df = scrape_jobs(site_name=["indeed", "naukri"], search_term=q, location=location, results_wanted=25, hours_old=96, country_indeed="India")
    for r in df.to_dict("records"):
        yield dict(source=f"{r.get('site')}", company=str(r.get("company") or ""), title=str(r.get("title") or ""), location=str(r.get("location") or "") + (" remote" if r.get("is_remote") else ""), url=str(r.get("job_url") or ""), description=str(r.get("description") or "")[:6000], posted=str(r.get("date_posted") or ""), ext_id="js-" + str(r.get("id") or r.get("job_url")))
