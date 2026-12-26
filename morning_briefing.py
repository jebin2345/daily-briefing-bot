import os
import requests
from datetime import datetime, timezone, timedelta

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
NEWSAPI_KEY = os.environ["NEWSAPI_KEY"]
SERPAPI_KEY = os.environ["SERPAPI_KEY"]

IST = timezone(timedelta(hours=5, minutes=30))
now_ist = datetime.now(IST)

def send_telegram(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    for i in range(0, len(text), 4000):
        resp = requests.post(url, data={
            "chat_id": CHAT_ID,
            "text": text[i:i+4000],
            "parse_mode": "Markdown",
            "disable_web_page_preview": True
        })
        if not resp.ok:
            # Fallback to plain text if a news headline breaks Markdown formatting
            requests.post(url, data={
                "chat_id": CHAT_ID,
                "text": text[i:i+4000],
                "disable_web_page_preview": True
            })

def get_tech_news():
    r = requests.get("https://newsapi.org/v2/everything", params={
        "q": "AI OR fullstack OR data engineering",
        "language": "en", "sortBy": "publishedAt",
        "pageSize": 5, "apiKey": NEWSAPI_KEY
    }).json()
    return r.get("articles", [])

def get_india_news():
    r = requests.get("https://newsapi.org/v2/top-headlines", params={
        "country": "in", "pageSize": 8, "apiKey": NEWSAPI_KEY
    }).json()
    return r.get("articles", [])

def get_verse():
    return requests.get("https://bible-api.com/?random=verse").json()

def get_jobs():
    r = requests.get("https://serpapi.com/search", params={
        "engine": "google_jobs",
        "q": "full stack AI data engineer",
        "location": "Tamil Nadu, India",
        "api_key": SERPAPI_KEY
    }).json()
    return r.get("jobs_results", [])[:5]

def reminders():
    out = []
    if now_ist.weekday() == 4:  # Friday
        out.append("📋 It's Friday — fill your timesheet!")
    if now_ist.day == 14:
        out.append("📑 It's the 14th — time to regularize attendance.")
    return out

def build_message():
    msg = f"☀️ *Morning Briefing — {now_ist.strftime('%d %b %Y')}*\n\n"

    msg += "🧠 *Tech Deep Dive (AI/Fullstack/Data):*\n"
    for a in get_tech_news():
        desc = (a.get("description") or "")[:200]
        msg += f"• *{a.get('title', 'No title')}*\n  {desc}\n  🔗 {a.get('url', '')}\n\n"

    msg += "📰 *India & TN Headlines:*\n"
    for a in get_india_news():
        msg += f"• {a.get('title', 'No title')} — {a.get('url', '')}\n"

    v = get_verse()
    if "text" in v:
        msg += f"\n📖 *Verse of the day:*\n_{v['text'].strip()}_ — {v.get('reference', '')}\n"

    r = reminders()
    if r:
        msg += "\n⏰ *Reminders:*\n" + "\n".join(r) + "\n"

    msg += "\n💼 *Job Matches:*\n"
    jobs = get_jobs()
    if jobs:
        for j in jobs:
            link = (j.get("related_links") or [{}])[0].get("link", "")
            msg += f"• {j.get('title', '')} at {j.get('company_name', '')}\n  {link}\n\n"
    else:
        msg += "No job matches returned today.\n"

    return msg

if __name__ == "__main__":
    send_telegram(build_message())
