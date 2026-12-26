import os
import random
import requests
from datetime import datetime, timezone, timedelta

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
NEWSAPI_KEY = os.environ["NEWSAPI_KEY"]
SERPAPI_KEY = os.environ["SERPAPI_KEY"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

GEMINI_MODEL = "gemini-3.8-flash"  # Free-tier model (replaces retired gemini-2.0-flash)
IST = timezone(timedelta(hours=5, minutes=30))
now_ist = datetime.now(IST)

VERSES = [
    {"text": "I can do all things through Christ who strengthens me.", "ref": "Philippians 4:13"},
    {"text": "The Lord is my shepherd; I shall not want.", "ref": "Psalm 23:1"},
    {"text": "For I know the plans I have for you, declares the Lord, plans to prosper you and not to harm you.", "ref": "Jeremiah 29:11"},
    {"text": "Trust in the Lord with all your heart, and do not lean on your own understanding.", "ref": "Proverbs 3:5"},
    {"text": "Be strong and courageous. Do not fear or be in dread, for the Lord your God is with you wherever you go.", "ref": "Joshua 1:9"},
    {"text": "And we know that for those who love God all things work together for good.", "ref": "Romans 8:28"},
    {"text": "But they who wait for the Lord shall renew their strength; they shall mount up with wings like eagles.", "ref": "Isaiah 40:31"},
    {"text": "Cast all your anxiety on him because he cares for you.", "ref": "1 Peter 5:7"},
    {"text": "Commit your work to the Lord, and your plans will be established.", "ref": "Proverbs 16:3"},
    {"text": "The joy of the Lord is your strength.", "ref": "Nehemiah 8:10"},
]

def send_telegram(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    for i in range(0, len(text), 4000):
        chunk = text[i:i+4000]
        r = requests.post(url, data={
            "chat_id": CHAT_ID,
            "text": chunk,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True,
        })
        if not r.ok:
            print("Telegram Markdown error, retrying plain text:", r.text)
            requests.post(url, data={
                "chat_id": CHAT_ID,
                "text": chunk,
                "disable_web_page_preview": True,
            })

def gemini_explain(prompt):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    body = {"contents": [{"parts": [{"text": prompt}]}]}
    r = requests.post(url, json=body)
    try:
        return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (KeyError, IndexError):
        print("Gemini error:", r.text)
        return "(explanation unavailable today)"

def get_tech_news():
    r = requests.get("https://newsapi.org/v2/everything", params={
        "q": "artificial intelligence OR full stack development OR data engineering",
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": 5,
        "apiKey": NEWSAPI_KEY,
    }).json()
    return r.get("articles", [])

def get_india_news():
    r = requests.get("https://newsapi.org/v2/everything", params={
        "q": 'India OR "Tamil Nadu"',
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": 10,
        "apiKey": NEWSAPI_KEY,
    }).json()
    return r.get("articles", [])

def get_verse():
    return random.choice(VERSES)

def get_jobs():
    r = requests.get("https://serpapi.com/search", params={
        "engine": "google_jobs",
        "q": "full stack AI data engineer",
        "location": "Tamil Nadu, India",
        "api_key": SERPAPI_KEY,
    }).json()
    jobs = r.get("jobs_results", [])[:5]
    out = []
    for j in jobs:
        apply_opts = j.get("apply_options", [])
        link = apply_opts[0].get("link", "") if apply_opts else ""
        out.append({
            "title": j.get("title", ""),
            "company": j.get("company_name", ""),
            "link": link,
            "desc": (j.get("description", "") or "")[:150],
        })
    return out

def reminders():
    out = []
    if now_ist.weekday() == 4:  # Friday
        out.append("📋 It's Friday — fill your timesheet!")
    if now_ist.day == 14:
        out.append("📑 It's the 14th — time to regularize attendance.")
    return out

def build_message():
    msg = f"☀️ *Morning Briefing — {now_ist.strftime('%d %b %Y')}*\n\n"
    msg += "🧠 *Tech Deep Dive (AI/Fullstack/Data):*\n\n"

    articles = get_tech_news()
    if articles:
        headlines = "\n".join(
            f"- {a.get('title', '')}: {a.get('description', '')}" for a in articles[:3]
        )
        prompt = f"""Here are today's tech headlines about AI, fullstack, and data:
{headlines}

For EACH headline, write a short technical briefing in this exact structure:
WHAT: (what happened, 1 sentence)
WHY: (why it matters, 1-2 sentences)
WHEN: (timeline/urgency if relevant, 1 sentence)
HOW: (brief technical explanation, 1-2 sentences)

Keep it punchy, like explaining to a fellow engineer over coffee. Separate each headline's breakdown clearly."""
        msg += gemini_explain(prompt) + "\n\n"
        msg += "🔗 *Links:*\n"
        for a in articles:
            msg += f"• {a.get('url', '')}\n"
    else:
        msg += "(no tech news returned today)\n"

    msg += "\n📰 *India & TN Headlines:*\n"
    india_news = get_india_news()
    if not india_news:
        msg += "(no results today)\n"
    for a in india_news:
        msg += f"• {a.get('title', 'No title')} — {a.get('url', '')}\n"

    v = get_verse()
    msg += f"\n📖 *Verse of the day:*\n_{v['text']}_ — {v['ref']}\n"
    verse_prompt = (
        f'Give a short (2-3 sentence), warm, motivational reflection on this Bible verse '
        f'for someone starting their workday: "{v["text"]}" ({v["ref"]})'
    )
    msg += f"💭 {gemini_explain(verse_prompt)}\n"

    r = reminders()
    if r:
        msg += "\n⏰ *Reminders:*\n" + "\n".join(r) + "\n"

    msg += "\n💼 *Job Matches:*\n"
    jobs = get_jobs()
    if not jobs:
        msg += "(no matches today)\n"
    for j in jobs:
        msg += f"• *{j['title']}* at {j['company']}\n"
        if j["desc"]:
            msg += f"  {j['desc']}...\n"
        if j["link"]:
            msg += f"  🔗 {j['link']}\n"
        msg += "\n"

    return msg

if __name__ == "__main__":
    send_telegram(build_message())
