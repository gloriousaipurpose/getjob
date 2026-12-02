"""apply.py <job_id> [--submit] [--headless]: opens the form, fills it, saves a screenshot, waits for you."""
import argparse, os, re, sys, yaml, db, scoring
from playwright.sync_api import sync_playwright
FIELDS = [(r"first\s*name", "first_name"), (r"last\s*name|surname", "last_name"), (r"full\s*name|^name\b", "full_name"), (r"e-?mail", "email"), (r"phone|mobile", "phone"),
    (r"linkedin", "linkedin"), (r"github", "github"), (r"website|portfolio", "portfolio"), (r"current.*(ctc|salary|compensation)", "current_ctc"),
    (r"expected.*(ctc|salary|compensation)", "expected_ctc"), (r"notice", "notice_period"), (r"years.*experience", "years_experience"), (r"location|city|where.*based", "location")]
LBL = """el => { let t = el.getAttribute('aria-label') || ''; if (!t && el.id) { const l = document.querySelector('label[for="' + el.id + '"]'); if (l) t = l.innerText; }
  if (!t) { const l = el.closest('label'); if (l) t = l.innerText; } return (t || el.placeholder || el.name || '').trim(); }"""
SEL = "input:not([type=hidden]):not([type=file]):not([type=checkbox]):not([type=radio]):not([type=submit]), textarea"
def url_for(j):
    u = j["url"].rstrip("/")
    if j["source"] == "lever" and not u.endswith("/apply"): return u + "/apply"
    if j["source"] == "ashby" and not u.endswith("/application"): return u + "/application"
    return j["url"]
def fill(page, prof, answers, cfg=None):
    if scoring.is_blocked_company(page.url, cfg):
        raise RuntimeError(f"Blocked company/domain URL: {page.url}")
    done, missing = [], []
    for fr in page.frames:
        for el in fr.locator(SEL).all():
            try:
                if not el.is_visible() or el.input_value(): continue
                lab = el.evaluate(LBL)
                key = next((k for rx, k in FIELDS if re.search(rx, lab, re.I)), None)
                val = prof.get(key) if key else next((v for k, v in (answers or {}).items() if k.lower() in lab.lower()), None)
                if val: el.fill(str(val)); done.append(lab)
                elif el.get_attribute("required") is not None or el.get_attribute("aria-required") == "true": missing.append(lab)
            except Exception: continue
        try:
            f = fr.locator("input[type=file]")
            if f.count(): f.first.set_input_files(prof["resume_path"]); done.append("resume")
        except Exception as e: print("resume upload failed:", e)
    return done, missing
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("job_id", type=int); ap.add_argument("--submit", action="store_true"); ap.add_argument("--headless", action="store_true"); a = ap.parse_args()
    c = yaml.safe_load(open("config.yaml")); prof = c["profile"]; prof["full_name"] = f"{prof['first_name']} {prof['last_name']}"
    job = db.get(a.job_id); os.makedirs("proof", exist_ok=True)
    if not job or scoring.is_blocked_company(job, c):
        print(f"Blocked: refusing to open or fill job_id={a.job_id} (excluded company)."); sys.exit(1)
    with sync_playwright() as p:
        b = p.chromium.launch(headless=a.headless); pg = b.new_page(); pg.goto(url_for(job), wait_until="domcontentloaded"); pg.wait_for_timeout(3000)
        page_blob = " ".join(x for x in (pg.url, pg.title(), pg.locator("body").inner_text()[:8000] if pg.locator("body").count() else "") if x)
        if scoring.is_blocked_company(page_blob, c):
            b.close(); print(f"Blocked: page matched excluded company ({pg.url})."); sys.exit(1)
        done, missing = fill(pg, prof, c.get("answers"), c); print("Filled:", done, "\nStill empty (you answer):", missing)
        if a.submit and not missing:
            pg.get_by_role("button", name=re.compile(r"submit|apply", re.I)).last.click(); pg.wait_for_timeout(4000)
            pg.screenshot(path=f"proof/{a.job_id}.png"); db.set_status(a.job_id, "applied"); print("Submitted.")
        elif not a.headless:
            pg.screenshot(path=f"proof/{a.job_id}-filled.png"); print("Review the form, answer the rest, click Submit yourself, then press 'Mark applied' in the dashboard."); pg.wait_for_event("close", timeout=0)
        b.close()
