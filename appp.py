"""
Job Application Command Center v2
===================================
- Smarter entry-level scoring
- Manual quick-log for LinkedIn jobs
- Better job sources
- Full tracker with status updates

pip install streamlit pandas requests
"""

import streamlit as st
import pandas as pd
import requests
import json
from datetime import datetime, date
from pathlib import Path
import urllib.parse

# ── Config ─────────────────────────────────────────────────────────────────────
TRACKER_FILE = Path("applications.csv")

MY_INFO = {
    "name": "Elijah Legall",
    "email": "eli718236@gmail.com",
    "phone": "(718) 908-7890",
    "location": "Brooklyn, NY",
    "linkedin": "https://www.linkedin.com/in/elijah-legall-8aa53b261/",
    "github": "https://github.com/elifloss",
    "university": "Penn State University",
    "degree": "B.S. Data Science",
    "grad_year": "2026",
    "years_exp": "0-1",
}

TARGET_ROLES = [
    "Data Scientist", "Data Analyst", "ML Engineer", "Analytics Engineer",
    "Quantitative Analyst", "Research Analyst", "Business Intelligence Analyst",
    "Sports Data Analyst", "Risk Analyst", "Junior Data Scientist",
    "Associate Data Scientist", "Data Science Associate"
]

MY_SKILLS = [
    "python", "sql", "machine learning", "data science", "pandas", "numpy",
    "scikit-learn", "tensorflow", "pytorch", "r", "statistics", "analytics",
    "visualization", "tableau", "deep learning", "regression", "classification",
    "random forest", "xgboost", "data mining", "etl", "streamlit", "plotly",
    "git", "jupyter", "neural network", "feature engineering", "forecasting",
    "time series", "a/b testing", "hypothesis testing", "nlp", "keras"
]

ENTRY_LEVEL_KEYWORDS = [
    "entry level", "entry-level", "junior", "associate", "new grad",
    "recent grad", "0-2 years", "1-2 years", "0-1 years", "early career",
    "campus hire", "university hire", "graduate", "intern to hire"
]

BLACKLIST_KEYWORDS = [
    "senior", "staff", "principal", "director", "manager", "lead",
    "10+ years", "8+ years", "7+ years", "6+ years", "5+ years",
    "top secret", "security clearance", "ts/sci", "vp ", "head of"
]

TARGET_LOCATIONS = ["new york", "nyc", "brooklyn", "remote", "hybrid", "manhattan"]

GOOD_COMPANIES = [
    "spotify", "netflix", "nbc", "espn", "pff", "sportradar", "stats perform",
    "capital one", "jpmorgan", "bloomberg", "nielsen", "peloton", "squarespace",
    "betterment", "robinhood", "coinbase", "draftkings", "fanduel", "nfl", "nba"
]

# ── Styling ────────────────────────────────────────────────────────────────────
st.set_page_config(page_title="Job Command Center", page_icon="🎯", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bebas+Neue&family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600&display=swap');
html, body, [class*="css"] { font-family: 'IBM Plex Sans', sans-serif; background-color: #0a0a0a; color: #e8e8e8; }
h1, h2, h3 { font-family: 'Bebas Neue', sans-serif; letter-spacing: 2px; }
div[data-testid="stMetric"] { background: #141414; border: 1px solid #2a2a2a; border-left: 3px solid #00ff87; padding: 0.75rem 1rem; border-radius: 3px; }
.stTabs [data-baseweb="tab"] { font-family: 'IBM Plex Mono', monospace; font-size: 0.75rem; letter-spacing: 1px; text-transform: uppercase; color: #666; }
.stTabs [aria-selected="true"] { color: #00ff87 !important; }
.info-box { background: #141414; border: 1px solid #2a2a2a; padding: 0.75rem 1rem; border-radius: 4px; font-family: 'IBM Plex Mono', monospace; font-size: 0.8rem; color: #888; margin-bottom: 0.5rem; }
</style>
""", unsafe_allow_html=True)

# ── Tracker Functions ──────────────────────────────────────────────────────────
def load_tracker():
    if TRACKER_FILE.exists():
        return pd.read_csv(TRACKER_FILE)
    return pd.DataFrame(columns=[
        "date_applied", "company", "role", "location", "url",
        "source", "score", "status", "notes", "follow_up_date"
    ])

def save_tracker(df):
    df.to_csv(TRACKER_FILE, index=False)

def add_application(company, role, location, url, source, score, notes=""):
    df = load_tracker()
    new_row = {
        "date_applied": date.today().strftime("%Y-%m-%d"),
        "company": company,
        "role": role,
        "location": location,
        "url": url,
        "source": source,
        "score": score,
        "status": "Applied",
        "notes": notes,
        "follow_up_date": ""
    }
    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    save_tracker(df)
    return df

# ── Job Scoring ────────────────────────────────────────────────────────────────
def score_job(title, description, location=""):
    score = 0
    reasons = []
    text = (title + " " + description + " " + location).lower()

    # Hard blacklist — penalize heavily
    for kw in BLACKLIST_KEYWORDS:
        if kw in text:
            score -= 40
            reasons.append(f"⚠️ Penalized: {kw}")

    # Role match
    for role in TARGET_ROLES:
        if role.lower() in text:
            score += 20
            reasons.append(f"✅ Role: {role}")
            break

    # Entry level bonus — this is the key fix
    for kw in ENTRY_LEVEL_KEYWORDS:
        if kw in text:
            score += 30
            reasons.append(f"✅ Entry level friendly: {kw}")
            break

    # Skills match
    matched = [s for s in MY_SKILLS if s in text]
    skill_score = min(25, len(matched) * 3)
    score += skill_score
    if matched:
        reasons.append(f"✅ Skills: {', '.join(matched[:4])}")

    # Location
    if any(loc in text for loc in TARGET_LOCATIONS):
        score += 15
        reasons.append("✅ Location match")

    # Target company bonus
    if any(c in text for c in GOOD_COMPANIES):
        score += 10
        reasons.append("✅ Target company")

    # Sports analytics bonus
    if any(k in text for k in ["sports", "nfl", "nba", "mlb", "espn", "athletic"]):
        score += 10
        reasons.append("✅ Sports analytics")

    # Finance bonus
    if any(k in text for k in ["quant", "fintech", "trading", "financial", "risk"]):
        score += 5
        reasons.append("✅ Finance/quant")

    score = max(0, min(100, score))
    return score, reasons

# ── Job Search ─────────────────────────────────────────────────────────────────
def search_remotive(query):
    try:
        url = f"https://remotive.com/api/remote-jobs?search={urllib.parse.quote(query)}&limit=20"
        r = requests.get(url, timeout=10)
        if r.status_code == 200:
            results = []
            for j in r.json().get("jobs", []):
                score, reasons = score_job(j.get("title",""), j.get("description",""), j.get("candidate_required_location",""))
                results.append({
                    "title": j.get("title",""),
                    "company": j.get("company_name",""),
                    "location": j.get("candidate_required_location","Remote"),
                    "url": j.get("url",""),
                    "description": j.get("description","")[:400],
                    "source": "Remotive",
                    "score": score,
                    "reasons": reasons,
                    "posted": j.get("publication_date","")[:10]
                })
            return results
    except: pass
    return []

def search_jobicy(query):
    try:
        url = f"https://jobicy.com/api/v2/remote-jobs?count=20&industry=data-science&tag={urllib.parse.quote(query)}"
        r = requests.get(url, timeout=10)
        if r.status_code == 200:
            results = []
            for j in r.json().get("jobs", []):
                score, reasons = score_job(j.get("jobTitle",""), j.get("jobDescription",""), j.get("jobGeo",""))
                results.append({
                    "title": j.get("jobTitle",""),
                    "company": j.get("companyName",""),
                    "location": j.get("jobGeo","Remote"),
                    "url": j.get("url",""),
                    "description": j.get("jobExcerpt","")[:400],
                    "source": "Jobicy",
                    "score": score,
                    "reasons": reasons,
                    "posted": j.get("pubDate","")[:10]
                })
            return results
    except: pass
    return []

def search_arbeitnow(query):
    """Arbeitnow - free jobs API with good entry level filtering"""
    try:
        url = f"https://www.arbeitnow.com/api/job-board-api?search={urllib.parse.quote(query)}"
        r = requests.get(url, timeout=10)
        if r.status_code == 200:
            results = []
            for j in r.json().get("data", [])[:20]:
                score, reasons = score_job(j.get("title",""), j.get("description",""), j.get("location",""))
                results.append({
                    "title": j.get("title",""),
                    "company": j.get("company_name",""),
                    "location": j.get("location","Remote"),
                    "url": j.get("url",""),
                    "description": j.get("description","")[:400],
                    "source": "Arbeitnow",
                    "score": score,
                    "reasons": reasons,
                    "posted": j.get("created_at","")[:10]
                })
            return results
    except: pass
    return []

def generate_cover_note(company, role, job_desc):
    skills_mentioned = [s for s in MY_SKILLS if s in job_desc.lower()][:4]
    skills_str = ", ".join(skills_mentioned) if skills_mentioned else "Python, machine learning, and statistical modeling"
    return f"""Hi [Hiring Manager],

I came across the {role} role at {company} and wanted to reach out directly.

I'm a recent Penn State Data Science grad who builds things end to end. My most relevant work: I built a position-neutral WAR model for NFL players using EPA-based attribution and team-adjusted regression, deployed as a live Streamlit dashboard. I also built a fraud detection pipeline (ROC-AUC 0.977, 93% precision on 284K real transactions) and a quantitative equity strategy with a live daily signal generator.

My skills align well with what you're looking for — particularly {skills_str}.

GitHub: https://github.com/elifloss
LinkedIn: https://www.linkedin.com/in/elijah-legall-8aa53b261/

Would love 15 minutes to learn more about the team.

Best,
Elijah Legall
(718) 908-7890"""

# ── Session State ──────────────────────────────────────────────────────────────
if "jobs" not in st.session_state:
    st.session_state.jobs = []

# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown("# JOB APPLICATION COMMAND CENTER")
st.markdown("<p style='font-family:IBM Plex Mono,monospace;color:#555;font-size:0.8rem;letter-spacing:1px;'>FIND · SCORE · TRACK · APPLY</p>", unsafe_allow_html=True)
st.markdown("---")

# ── Sidebar ────────────────────────────────────────────────────────────────────
st.sidebar.markdown("## 🎯 Search Settings")
search_query = st.sidebar.selectbox("Role", TARGET_ROLES)
min_score = st.sidebar.slider("Min Score", 0, 100, 20)
st.sidebar.markdown("---")
st.sidebar.markdown(f"<div style='font-family:IBM Plex Mono,monospace;font-size:0.7rem;color:#555;'>{MY_INFO['name']}<br>{MY_INFO['email']}<br>{MY_INFO['location']}</div>", unsafe_allow_html=True)

# ── Tabs ───────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs(["FIND JOBS", "QUICK LOG", "TRACKER", "OUTREACH", "MY INFO"])

# ── TAB 1: FIND JOBS ──────────────────────────────────────────────────────────
with tab1:
    col1, col2, col3, col4 = st.columns([2,1,1,1])
    tracker_df = load_tracker()
    with col1:
        if st.button("🔍 Search All Job Boards", use_container_width=True):
            with st.spinner("Searching Remotive, Jobicy, Arbeitnow..."):
                all_jobs = []
                all_jobs.extend(search_remotive(search_query))
                all_jobs.extend(search_jobicy(search_query))
                all_jobs.extend(search_arbeitnow(search_query))
                seen = set()
                unique = []
                for j in all_jobs:
                    if j["url"] not in seen:
                        seen.add(j["url"])
                        unique.append(j)
                st.session_state.jobs = sorted(unique, key=lambda x: x["score"], reverse=True)

    with col2:
        today_count = len(tracker_df[tracker_df["date_applied"] == date.today().strftime("%Y-%m-%d")]) if len(tracker_df) > 0 else 0
        st.metric("Applied Today", today_count)
    with col3:
        st.metric("Total Applied", len(tracker_df))
    with col4:
        goal_pct = min(100, int((today_count / 10) * 100))
        st.metric("Daily Goal", f"{today_count}/10")

    if st.session_state.jobs:
        jobs = [j for j in st.session_state.jobs if j["score"] >= min_score]
        st.markdown(f"### {len(jobs)} jobs found (score ≥ {min_score})")

        for i, job in enumerate(jobs):
            score = job["score"]
            icon = "🟢" if score >= 55 else "🟡" if score >= 35 else "🔴"
            with st.expander(f"{icon} {job['company']} — {job['title']} | Score: {score}", expanded=False):
                col_a, col_b = st.columns([3,1])
                with col_a:
                    st.markdown(f"**{job['title']}** at **{job['company']}**")
                    st.markdown(f"📍 {job['location']} · 📅 {job.get('posted','N/A')} · Source: {job['source']}")
                    st.markdown(f"**Scoring:** {' · '.join(job['reasons'][:5])}")
                    st.markdown(f"_{job['description'][:300]}..._")
                with col_b:
                    notes = st.text_input("Notes", key=f"notes_{i}", placeholder="Optional")
                    if st.button("✅ Mark Applied", key=f"apply_{i}"):
                        add_application(job["company"], job["title"], job["location"], job["url"], job["source"], score, notes)
                        st.success("Logged!")
                        st.rerun()
                    st.markdown(f"[Open Job →]({job['url']})")

# ── TAB 2: QUICK LOG (LinkedIn manual entry) ──────────────────────────────────
with tab2:
    st.markdown("### Quick Log — LinkedIn & Manual Applications")
    st.markdown("Found a job on LinkedIn or another site? Log it here in seconds.")

    col1, col2 = st.columns(2)
    with col1:
        ql_company = st.text_input("Company *", placeholder="e.g. Spotify")
        ql_role = st.text_input("Role *", placeholder="e.g. Data Analyst")
        ql_location = st.text_input("Location", placeholder="e.g. New York / Remote")
    with col2:
        ql_url = st.text_input("Job URL", placeholder="Paste the job link")
        ql_source = st.selectbox("Source", ["LinkedIn", "Indeed", "Company Website", "Referral", "Handshake", "Wellfound", "Other"])
        ql_notes = st.text_input("Notes", placeholder="e.g. referral from John, applied via easy apply")

    ql_desc = st.text_area("Paste job description (for auto-scoring)", height=100, placeholder="Optional — paste JD to get a match score")

    if st.button("➕ Log Application", use_container_width=True):
        if ql_company and ql_role:
            score, _ = score_job(ql_role, ql_desc, ql_location)
            add_application(ql_company, ql_role, ql_location, ql_url, ql_source, score, ql_notes)
            st.success(f"Logged: {ql_role} at {ql_company} (Score: {score})")
            st.rerun()
        else:
            st.warning("Company and role are required.")

    st.markdown("---")
    st.markdown("### LinkedIn Search Tips")
    st.markdown("""
Use these filters on LinkedIn for best results:

- **Experience level:** Entry level
- **Date posted:** Past week  
- **Job type:** Full-time
- **Keywords to try:** "data analyst", "data scientist", "analytics", "machine learning engineer"
- **Locations:** New York City + Remote

Best companies to target right now: Capital One, JPMorgan, Nielsen, Spotify, Peloton, Squarespace, Betterment, DraftKings, FanDuel, PFF, Sportradar, The Athletic, Bloomberg, Deloitte Analytics, Accenture Data & AI
    """)

# ── TAB 3: TRACKER ────────────────────────────────────────────────────────────
with tab3:
    st.markdown("### Application Tracker")
    tracker_df = load_tracker()

    if len(tracker_df) == 0:
        st.info("No applications logged yet. Use FIND JOBS or QUICK LOG to add applications.")
    else:
        c1, c2, c3, c4 = st.columns(4)
        with c1: st.metric("Total Applied", len(tracker_df))
        with c2:
            week_ago = (pd.Timestamp.now() - pd.Timedelta(days=7))
            this_week = len(tracker_df[pd.to_datetime(tracker_df["date_applied"]) >= week_ago])
            st.metric("This Week", this_week)
        with c3: st.metric("Avg Score", f"{tracker_df['score'].mean():.0f}")
        with c4:
            responses = len(tracker_df[tracker_df["status"] != "Applied"])
            st.metric("Responses", responses)

        status_filter = st.selectbox("Filter", ["All", "Applied", "Screening", "Interview", "Offer", "Rejected", "Ghosted"])
        display_df = tracker_df if status_filter == "All" else tracker_df[tracker_df["status"] == status_filter]

        edited_df = st.data_editor(
            display_df,
            use_container_width=True,
            column_config={
                "url": st.column_config.LinkColumn("Link"),
                "status": st.column_config.SelectboxColumn("Status", options=["Applied","Screening","Interview","Offer","Rejected","Ghosted"]),
                "score": st.column_config.NumberColumn("Score", min_value=0, max_value=100),
            },
            hide_index=True
        )

        col1, col2 = st.columns(2)
        with col1:
            if st.button("Save Changes", use_container_width=True):
                save_tracker(edited_df)
                st.success("Saved.")
        with col2:
            st.download_button("📥 Export CSV", tracker_df.to_csv(index=False), "applications.csv", "text/csv", use_container_width=True)

        # Follow-up reminders
        if len(tracker_df) > 0:
            applied = tracker_df[tracker_df["status"] == "Applied"]
            applied["date_applied"] = pd.to_datetime(applied["date_applied"])
            old = applied[applied["date_applied"] < pd.Timestamp.now() - pd.Timedelta(days=7)]
            if len(old) > 0:
                st.markdown("---")
                st.markdown(f"### ⏰ Follow Up ({len(old)} applications > 7 days old)")
                st.dataframe(old[["company","role","date_applied","url"]].rename(columns={"date_applied":"Applied"}), use_container_width=True, hide_index=True)

# ── TAB 4: OUTREACH ───────────────────────────────────────────────────────────
with tab4:
    st.markdown("### Outreach Message Generator")
    col1, col2 = st.columns(2)
    with col1:
        company_name = st.text_input("Company", placeholder="e.g. Spotify")
        role_name = st.text_input("Role", placeholder="e.g. Data Scientist")
    with col2:
        job_desc_input = st.text_area("Job Description (optional)", height=120)

    if st.button("Generate Message"):
        if company_name and role_name:
            msg = generate_cover_note(company_name, role_name, job_desc_input)
            st.text_area("Copy and send on LinkedIn or email", msg, height=320)
        else:
            st.warning("Enter company and role.")

    st.markdown("---")
    st.markdown("### The Outreach Playbook")
    st.markdown("""
1. Find a data person at the company on LinkedIn
2. Send a connection request mentioning you're interested in the data team
3. Once connected, send the message above
4. Follow up once after 5-7 days if no response
5. Never ask for a job in the first message — ask for a conversation

**This gets more callbacks than cold applications alone.**
    """)

# ── TAB 5: MY INFO ────────────────────────────────────────────────────────────
with tab5:
    st.markdown("### Your Information")
    col1, col2 = st.columns(2)
    with col1:
        for key in ["name","email","phone","location"]:
            st.markdown(f"<div class='info-box'><span style='color:#555;'>{key.upper()}</span><br><span style='color:#e8e8e8;'>{MY_INFO[key]}</span></div>", unsafe_allow_html=True)
    with col2:
        for key in ["linkedin","github","university","degree"]:
            st.markdown(f"<div class='info-box'><span style='color:#555;'>{key.upper()}</span><br><span style='color:#e8e8e8;'>{MY_INFO[key]}</span></div>", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### Quick Copy — Application Fields")
    fields = {
        "Full Name": MY_INFO["name"],
        "Email": MY_INFO["email"],
        "Phone": MY_INFO["phone"],
        "City": "Brooklyn",
        "State": "New York",
        "LinkedIn URL": MY_INFO["linkedin"],
        "GitHub URL": MY_INFO["github"],
        "University": MY_INFO["university"],
        "Degree": MY_INFO["degree"],
        "Graduation Year": MY_INFO["grad_year"],
        "Years of Experience": MY_INFO["years_exp"],
        "Sponsorship Required": "No",
        "Authorized to work in US": "Yes",
    }
    for label, value in fields.items():
        c1, c2 = st.columns([2,3])
        with c1:
            st.markdown(f"<small style='color:#555;font-family:IBM Plex Mono,monospace;'>{label}</small>", unsafe_allow_html=True)
        with c2:
            st.code(value, language=None)
