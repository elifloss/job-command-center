"""
Job Application Command Center
================================
Finds relevant data science jobs, scores them against your profile,
lets you review and approve, then tracks everything automatically.

pip install streamlit pandas requests beautifulsoup4 python-dateutil
"""

import streamlit as st
import pandas as pd
import requests
import json
import time
import re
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
    "Sports Data Analyst", "Risk Analyst", "Data Engineer"
]

MY_SKILLS = [
    "python", "sql", "machine learning", "data science", "pandas", "numpy",
    "scikit-learn", "tensorflow", "pytorch", "r", "statistics", "analytics",
    "visualization", "tableau", "nlp", "deep learning", "regression",
    "classification", "random forest", "xgboost", "data mining", "etl",
    "streamlit", "git", "jupyter", "neural network", "feature engineering",
    "a/b testing", "hypothesis testing", "forecasting", "time series"
]

BLACKLIST_KEYWORDS = [
    "senior", "staff", "principal", "director", "manager", "lead",
    "10+ years", "8+ years", "7+ years", "6+ years", "5+ years",
    "top secret clearance", "security clearance"
]

TARGET_LOCATIONS = ["New York", "NYC", "Brooklyn", "Remote", "Hybrid"]

st.set_page_config(
    page_title="Job Command Center",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bebas+Neue&family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600&display=swap');

html, body, [class*="css"] {
    font-family: 'IBM Plex Sans', sans-serif;
    background-color: #0a0a0a;
    color: #e8e8e8;
}
h1, h2, h3 { font-family: 'Bebas Neue', sans-serif; letter-spacing: 2px; }
.job-card {
    background: #141414;
    border: 1px solid #2a2a2a;
    border-left: 4px solid #00ff87;
    padding: 1rem 1.25rem;
    border-radius: 4px;
    margin-bottom: 0.75rem;
}
.job-card-low { border-left-color: #ff4757; }
.job-card-med { border-left-color: #ffd166; }
.score-badge {
    font-family: 'Bebas Neue', sans-serif;
    font-size: 1.5rem;
    padding: 0.2rem 0.6rem;
    border-radius: 3px;
}
.score-high { background: #00ff8722; color: #00ff87; }
.score-med { background: #ffd16622; color: #ffd166; }
.score-low { background: #ff475722; color: #ff4757; }
div[data-testid="stMetric"] {
    background: #141414;
    border: 1px solid #2a2a2a;
    border-left: 3px solid #00ff87;
    padding: 0.75rem 1rem;
    border-radius: 3px;
}
.stTabs [data-baseweb="tab"] {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.75rem;
    letter-spacing: 1px;
    text-transform: uppercase;
    color: #666;
}
.stTabs [aria-selected="true"] { color: #00ff87 !important; }
.info-box {
    background: #141414;
    border: 1px solid #2a2a2a;
    padding: 0.75rem 1rem;
    border-radius: 4px;
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.8rem;
    color: #888;
    margin-bottom: 0.5rem;
}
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

    # Role match
    for role in TARGET_ROLES:
        if role.lower() in text:
            score += 25
            reasons.append(f"Role match: {role}")
            break

    # Skills match
    matched_skills = [s for s in MY_SKILLS if s in text]
    skill_score = min(30, len(matched_skills) * 3)
    score += skill_score
    if matched_skills:
        reasons.append(f"Skills: {', '.join(matched_skills[:5])}")

    # Location match
    loc_match = any(loc.lower() in text for loc in TARGET_LOCATIONS)
    if loc_match:
        score += 20
        reasons.append("Location match")

    # Entry level bonus
    entry_keywords = ["entry", "junior", "associate", "new grad", "0-2", "1-2", "recent grad"]
    if any(k in text for k in entry_keywords):
        score += 15
        reasons.append("Entry level friendly")

    # Sports analytics bonus
    sports_keywords = ["sports", "nfl", "nba", "mlb", "nhl", "athletic", "espn"]
    if any(k in text for k in sports_keywords):
        score += 10
        reasons.append("Sports analytics")

    # Finance/quant bonus
    finance_keywords = ["quant", "trading", "hedge", "fintech", "financial", "risk"]
    if any(k in text for k in finance_keywords):
        score += 5
        reasons.append("Finance/quant")

    # Blacklist penalty
    for kw in BLACKLIST_KEYWORDS:
        if kw in text:
            score -= 30
            reasons.append(f"Penalized: {kw}")
            break

    score = max(0, min(100, score))
    return score, reasons

# ── Job Search Functions ───────────────────────────────────────────────────────
def search_remotive(query="data scientist"):
    """Search Remotive.io - free remote jobs API"""
    try:
        url = f"https://remotive.com/api/remote-jobs?search={urllib.parse.quote(query)}&limit=20"
        r = requests.get(url, timeout=10)
        if r.status_code == 200:
            jobs = r.json().get("jobs", [])
            results = []
            for j in jobs:
                score, reasons = score_job(j.get("title",""), j.get("description",""), j.get("candidate_required_location",""))
                results.append({
                    "title": j.get("title", ""),
                    "company": j.get("company_name", ""),
                    "location": j.get("candidate_required_location", "Remote"),
                    "url": j.get("url", ""),
                    "description": j.get("description", "")[:500],
                    "source": "Remotive",
                    "score": score,
                    "reasons": reasons,
                    "posted": j.get("publication_date", "")[:10]
                })
            return sorted(results, key=lambda x: x["score"], reverse=True)
    except Exception as e:
        st.warning(f"Remotive search failed: {e}")
    return []

def search_adzuna(query="data scientist", location="New York"):
    """Search Adzuna - free API tier available"""
    try:
        # Using their public search endpoint
        params = {
            "q": query,
            "where": location,
            "results_per_page": 20,
            "sort_by": "date",
            "what_or": "data scientist analyst machine learning"
        }
        # Note: Adzuna requires free API keys - directing to their site if no keys
        url = f"https://api.adzuna.com/v1/api/jobs/us/search/1"
        app_id = st.session_state.get("adzuna_app_id", "")
        app_key = st.session_state.get("adzuna_app_key", "")

        if not app_id or not app_key:
            return []

        params["app_id"] = app_id
        params["app_key"] = app_key
        r = requests.get(url, params=params, timeout=10)
        if r.status_code == 200:
            jobs = r.json().get("results", [])
            results = []
            for j in jobs:
                score, reasons = score_job(j.get("title",""), j.get("description",""), j.get("location",{}).get("display_name",""))
                results.append({
                    "title": j.get("title", ""),
                    "company": j.get("company", {}).get("display_name", ""),
                    "location": j.get("location", {}).get("display_name", ""),
                    "url": j.get("redirect_url", ""),
                    "description": j.get("description", "")[:500],
                    "source": "Adzuna",
                    "score": score,
                    "reasons": reasons,
                    "posted": j.get("created", "")[:10]
                })
            return sorted(results, key=lambda x: x["score"], reverse=True)
    except Exception as e:
        pass
    return []

def search_github_jobs_alternative(query="data scientist"):
    """Search via Jobicy - another free jobs API"""
    try:
        url = f"https://jobicy.com/api/v2/remote-jobs?count=20&geo=usa&industry=data-science&tag={urllib.parse.quote(query)}"
        r = requests.get(url, timeout=10)
        if r.status_code == 200:
            data = r.json()
            jobs = data.get("jobs", [])
            results = []
            for j in jobs:
                score, reasons = score_job(j.get("jobTitle",""), j.get("jobDescription",""), j.get("jobGeo",""))
                results.append({
                    "title": j.get("jobTitle", ""),
                    "company": j.get("companyName", ""),
                    "location": j.get("jobGeo", "Remote"),
                    "url": j.get("url", ""),
                    "description": j.get("jobExcerpt", "")[:500],
                    "source": "Jobicy",
                    "score": score,
                    "reasons": reasons,
                    "posted": j.get("pubDate", "")[:10]
                })
            return sorted(results, key=lambda x: x["score"], reverse=True)
    except Exception as e:
        st.warning(f"Jobicy search failed: {e}")
    return []

def generate_cover_note(company, role, job_desc):
    """Generate a tailored outreach message"""
    skills_mentioned = [s for s in MY_SKILLS if s in job_desc.lower()][:4]
    skills_str = ", ".join(skills_mentioned) if skills_mentioned else "Python, machine learning, and statistical modeling"

    return f"""Hi [Hiring Manager],

I came across the {role} role at {company} and wanted to reach out directly.

I'm a recent Penn State Data Science grad who builds things end to end. My most relevant work: I built a position-neutral WAR model for NFL players using EPA-based attribution and team-adjusted regression, deployed as a live Streamlit dashboard. I also built a fraud detection pipeline (ROC-AUC 0.977, 93% precision on 284K real transactions) and a quantitative equity strategy with a live daily signal generator.

My skills align well with what you're looking for — particularly {skills_str}.

GitHub with all projects: https://github.com/elifloss
LinkedIn: https://www.linkedin.com/in/elijah-legall-8aa53b261/

Would love 15 minutes to learn more about the team. Happy to share anything else.

Best,
Elijah Legall
(718) 908-7890"""

# ── Session State ──────────────────────────────────────────────────────────────
if "jobs" not in st.session_state:
    st.session_state.jobs = []
if "search_done" not in st.session_state:
    st.session_state.search_done = False

# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown("# JOB APPLICATION COMMAND CENTER")
st.markdown("<p style='font-family: IBM Plex Mono, monospace; color:#555; font-size:0.8rem; letter-spacing:1px;'>FIND · SCORE · TRACK · APPLY</p>", unsafe_allow_html=True)
st.markdown("---")

# ── Sidebar ────────────────────────────────────────────────────────────────────
st.sidebar.markdown("## 🎯 Search Settings")
search_query = st.sidebar.selectbox("Role", TARGET_ROLES, index=0)
search_location = st.sidebar.selectbox("Location", ["Remote", "New York", "NYC", "Hybrid"], index=0)
min_score = st.sidebar.slider("Minimum Score", 0, 100, 30)
st.sidebar.markdown("---")
st.sidebar.markdown("### Adzuna API (optional)")
st.sidebar.markdown("<small style='color:#555;'>Free at developer.adzuna.com — adds 10K+ more jobs</small>", unsafe_allow_html=True)
adzuna_id = st.sidebar.text_input("App ID", type="password")
adzuna_key = st.sidebar.text_input("App Key", type="password")
if adzuna_id: st.session_state["adzuna_app_id"] = adzuna_id
if adzuna_key: st.session_state["adzuna_app_key"] = adzuna_key

st.sidebar.markdown("---")
st.sidebar.markdown(f"""
<div style='font-family: IBM Plex Mono, monospace; font-size: 0.7rem; color: #555;'>
{MY_INFO['name']}<br>
{MY_INFO['email']}<br>
{MY_INFO['location']}<br>
Penn State DS '26
</div>
""", unsafe_allow_html=True)

# ── Tabs ───────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["FIND JOBS", "TRACKER", "OUTREACH", "MY INFO"])

# ── TAB 1: FIND JOBS ──────────────────────────────────────────────────────────
with tab1:
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        if st.button("🔍 Search Jobs", use_container_width=True):
            with st.spinner("Searching job boards..."):
                all_jobs = []
                all_jobs.extend(search_remotive(search_query))
                all_jobs.extend(search_github_jobs_alternative(search_query))
                all_jobs.extend(search_adzuna(search_query, search_location))

                # Deduplicate by URL
                seen = set()
                unique_jobs = []
                for j in all_jobs:
                    if j["url"] not in seen:
                        seen.add(j["url"])
                        unique_jobs.append(j)

                st.session_state.jobs = sorted(unique_jobs, key=lambda x: x["score"], reverse=True)
                st.session_state.search_done = True

    with col2:
        tracker_df = load_tracker()
        st.metric("Applied Today", len(tracker_df[tracker_df["date_applied"] == date.today().strftime("%Y-%m-%d")]) if len(tracker_df) > 0 else 0)
    with col3:
        st.metric("Total Applied", len(tracker_df))

    if st.session_state.search_done:
        jobs = [j for j in st.session_state.jobs if j["score"] >= min_score]
        st.markdown(f"### Found {len(jobs)} jobs (score ≥ {min_score})")

        for i, job in enumerate(jobs):
            score = job["score"]
            card_class = "job-card" if score >= 60 else "job-card-med" if score >= 40 else "job-card-low"
            badge_class = "score-high" if score >= 60 else "score-med" if score >= 40 else "score-low"

            with st.expander(f"{'🟢' if score >= 60 else '🟡' if score >= 40 else '🔴'} {job['company']} — {job['title']} | Score: {score}", expanded=False):
                col_a, col_b = st.columns([3, 1])
                with col_a:
                    st.markdown(f"**{job['title']}** at **{job['company']}**")
                    st.markdown(f"📍 {job['location']} · 📅 {job.get('posted','N/A')} · 🔗 [{job['source']}]({job['url']})")
                    st.markdown(f"**Why it scored {score}:** {' · '.join(job['reasons'][:4])}")
                    st.markdown(f"_{job['description'][:300]}..._")

                with col_b:
                    notes = st.text_input("Notes", key=f"notes_{i}", placeholder="Optional notes")
                    if st.button(f"✅ Mark Applied", key=f"apply_{i}"):
                        add_application(
                            job["company"], job["title"], job["location"],
                            job["url"], job["source"], score, notes
                        )
                        st.success(f"Logged: {job['company']}")
                        st.rerun()

                    st.markdown(f"[Open Job →]({job['url']})")

# ── TAB 2: TRACKER ────────────────────────────────────────────────────────────
with tab2:
    st.markdown("### Application Tracker")
    tracker_df = load_tracker()

    if len(tracker_df) == 0:
        st.info("No applications logged yet. Find and apply to jobs in the FIND JOBS tab.")
    else:
        # Stats
        c1, c2, c3, c4 = st.columns(4)
        with c1: st.metric("Total Applied", len(tracker_df))
        with c2: st.metric("This Week", len(tracker_df[pd.to_datetime(tracker_df["date_applied"]) >= pd.Timestamp.now() - pd.Timedelta(days=7)]))
        with c3: st.metric("Avg Score", f"{tracker_df['score'].mean():.0f}")
        with c4:
            responses = len(tracker_df[tracker_df["status"] != "Applied"])
            st.metric("Responses", responses)

        # Status filter
        status_filter = st.selectbox("Filter by Status", ["All", "Applied", "Screening", "Interview", "Offer", "Rejected"])
        display_df = tracker_df if status_filter == "All" else tracker_df[tracker_df["status"] == status_filter]

        # Editable table
        edited_df = st.data_editor(
            display_df,
            use_container_width=True,
            column_config={
                "url": st.column_config.LinkColumn("Link"),
                "status": st.column_config.SelectboxColumn(
                    "Status",
                    options=["Applied", "Screening", "Interview", "Offer", "Rejected", "Ghosted"]
                ),
                "score": st.column_config.NumberColumn("Score", min_value=0, max_value=100),
            },
            hide_index=True
        )

        if st.button("Save Changes"):
            save_tracker(edited_df)
            st.success("Saved.")

        st.download_button(
            "📥 Export to CSV",
            tracker_df.to_csv(index=False),
            "applications.csv",
            "text/csv"
        )

# ── TAB 3: OUTREACH ───────────────────────────────────────────────────────────
with tab3:
    st.markdown("### Outreach Message Generator")
    st.markdown("Generate a tailored cold outreach message for any company.")

    col1, col2 = st.columns(2)
    with col1:
        company_name = st.text_input("Company Name", placeholder="e.g. Spotify")
        role_name = st.text_input("Role", placeholder="e.g. Data Scientist")
    with col2:
        job_desc_input = st.text_area("Paste job description (optional)", height=120, placeholder="Paste the job description here for better tailoring...")

    if st.button("Generate Outreach Message"):
        if company_name and role_name:
            message = generate_cover_note(company_name, role_name, job_desc_input)
            st.text_area("Your Message (copy and send via LinkedIn or email)", message, height=350)
            st.success("Copy this message and send it directly to a data person at the company on LinkedIn.")
        else:
            st.warning("Enter company name and role.")

    st.markdown("---")
    st.markdown("### Cold Outreach Strategy")
    st.markdown("""
**The message that works:**
1. Find a data scientist or data manager at the company on LinkedIn
2. Send a connection request with a short note referencing your project
3. Once connected, send the generated message above
4. Follow up once after 5 to 7 days if no response

**Do not:** Ask for a job in the first message. Ask for feedback or a conversation instead.
    """)

# ── TAB 4: MY INFO ────────────────────────────────────────────────────────────
with tab4:
    st.markdown("### Your Information")
    st.markdown("Pre-filled for all applications. Update here if anything changes.")

    col1, col2 = st.columns(2)
    with col1:
        for key in ["name", "email", "phone", "location"]:
            st.markdown(f"""<div class='info-box'><span style='color:#555;'>{key.upper()}</span><br><span style='color:#e8e8e8;'>{MY_INFO[key]}</span></div>""", unsafe_allow_html=True)
    with col2:
        for key in ["linkedin", "github", "university", "degree"]:
            st.markdown(f"""<div class='info-box'><span style='color:#555;'>{key.upper()}</span><br><span style='color:#e8e8e8;'>{MY_INFO[key]}</span></div>""", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### Quick Copy — Common Application Fields")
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
        c1, c2 = st.columns([2, 3])
        with c1:
            st.markdown(f"<small style='color:#555; font-family: IBM Plex Mono, monospace;'>{label}</small>", unsafe_allow_html=True)
        with c2:
            st.code(value, language=None)
