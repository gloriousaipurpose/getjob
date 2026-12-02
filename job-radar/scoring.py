import json, os, re, requests
BLOCKED_COMPANIES = ("quantasis", "quantasis.com")
def blocked_terms(cfg=None):
    extra = (cfg or {}).get("search", {}).get("companies_exclude") or []
    return {str(t).strip().lower() for t in (*BLOCKED_COMPANIES, *extra) if t and str(t).strip()}
def is_blocked_company(job_or_text, cfg=None):
    """Return True if a job dict or text/URL matches a strictly excluded company/domain."""
    terms = blocked_terms(cfg)
    if isinstance(job_or_text, str):
        blob = job_or_text.lower()
    else:
        blob = " ".join(str(dict(job_or_text).get(k) or "") for k in ("company", "url", "title", "description", "source")).lower()
    return any(t in blob for t in terms)
def years_required(text):
    m = re.findall(r"(\d{1,2})\s*\+?\s*(?:-\s*\d{1,2}\s*)?(?:years|yrs)", text.lower())
    return min(int(x) for x in m) if m else None
def score(job, cfg):
    if is_blocked_company(job, cfg): return None
    s, title, loc = cfg["search"], job["title"].lower(), (job["location"] or "").lower()
    text = (title + " " + job["description"]).lower()
    if any(x in title for x in s["titles_exclude"]) or any(x in loc for x in s["locations_exclude"]): return None
    if loc.strip() and not any(x in loc for x in s["locations_include"]): return None
    matched, pts = [], 0
    for kw, w in s["title_keywords"].items():
        if kw in title: pts += w; matched.append(kw)
    for kw, w in cfg["skills"].items():
        if kw in text: pts += w; matched.append(kw)
    pts += 10 if "mumbai" in loc else 6 if any(x in loc for x in ("remote", "anywhere", "worldwide")) else 0
    y = years_required(text)
    if y and y > s["max_years_required"]: pts -= 15 * (y - s["max_years_required"])
    return (max(0, min(100, pts)), matched) if pts > 0 else None
def llm_rate(job, cfg):
    if is_blocked_company(job, cfg): return None
    key = cfg["llm"].get("gemini_key") or os.getenv("GEMINI_API_KEY")
    if not key: return None
    p = (f"Candidate: {cfg['resume_summary']}\nJob: {job['title']} at {job['company']} ({job['location']}).\n{job['description'][:3500]}\n"
         'Rate fit 0-100 (consider seniority vs about 2-3 years experience, and whether a person in India can take it). Reply JSON only: {"score":int,"reason":"one short sentence"}')
    try:
        r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{cfg['llm']['model']}:generateContent?key={key}",
            json={"contents": [{"parts": [{"text": p}]}], "generationConfig": {"responseMimeType": "application/json"}}, timeout=60)
        d = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"]); return int(d["score"]), str(d["reason"])
    except Exception as e:
        print("[llm]", e); return None
