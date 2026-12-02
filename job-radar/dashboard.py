import subprocess, sys
import pandas as pd
import streamlit as st
import db

st.set_page_config(page_title="Job Radar", layout="wide")
db.init()
STATUSES = ["new", "shortlisted", "applied", "interview", "rejected", "ignored"]

st.title("Job Radar")
rows = db.all_jobs()
if not rows:
    st.info("No jobs yet. Click 'Fetch jobs now' in the sidebar.")
df = pd.DataFrame(rows)

with st.sidebar:
    if st.button("Fetch jobs now"):
        with st.spinner("Fetching..."):
            subprocess.run([sys.executable, "scrape.py"])
        st.rerun()
    st.header("Filters")
    show = st.multiselect("Status", STATUSES, default=["new", "shortlisted"])
    min_score = st.slider("Min score", 0, 100, 30)
    q = st.text_input("Search title / company / skills")
    remote_only = st.checkbox("Remote only")
    if not df.empty:
        srcs = st.multiselect("Source", sorted(df.source.unique()), default=sorted(df.source.unique()))

if not df.empty:
    f = df[df.status.isin(show) & (df.score >= min_score) & df.source.isin(srcs)]
    if q:
        blob = (f.title + " " + f.company + " " + f.matched).str.lower()
        f = f[blob.str.contains(q.lower())]
    if remote_only:
        f = f[f.location.str.lower().str.contains("remote|anywhere|worldwide")]
    f = f.copy(); f["prepare"] = False
    c1, c2, c3 = st.columns(3)
    c1.metric("Showing", len(f)); c2.metric("New", int((df.status == "new").sum()))
    c3.metric("Applied", int((df.status == "applied").sum()))

    edited = st.data_editor(
        f[["id", "prepare", "status", "score", "title", "company", "location", "source", "matched", "url"]],
        hide_index=True, use_container_width=True, height=600,
        disabled=["score", "title", "company", "location", "source", "matched", "url"],
        column_config={
            "id": None,
            "status": st.column_config.SelectboxColumn(options=STATUSES),
            "prepare": st.column_config.CheckboxColumn("Prepare apply"),
            "url": st.column_config.LinkColumn("Link", display_text="Open"),
            "score": st.column_config.ProgressColumn("Match", min_value=0, max_value=100, format="%d"),
        })

    a, b = st.columns(2)
    if a.button("Save status changes"):
        orig = f.set_index("id").status
        for _, r in edited.iterrows():
            if r.status != orig[r.id]:
                db.set_status(int(r.id), r.status)
        st.rerun()
    if b.button("Open selected in auto-fill browser"):
        for _, r in edited[edited.prepare].iterrows():
            subprocess.Popen([sys.executable, "apply.py", str(int(r.id))])
        st.success("Browser windows opening. Review each form, then submit yourself.")
