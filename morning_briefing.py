import os
import re
import random
import requests
from datetime import datetime, timezone, timedelta

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
NEWSAPI_KEY = os.environ["NEWSAPI_KEY"]
SERPAPI_KEY = os.environ["SERPAPI_KEY"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

GEMINI_MODEL = "gemini-3.8-flash"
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

def clean_line(text):
    if not text:
        return ""
    return re.sub(r"\s+", " ", str(text)).strip()

def send_telegram(text):
    print("Sending morning briefing to Telegram...", flush=True)
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    for i in range(0, len(text), 4000):
        chunk = text[i:i+4000]
        r = requests.post(url, data={
            "chat_id": CHAT_ID,
            "text": chunk,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True,
        }, timeout=20)
        if not r.ok:
            print("Telegram Markdown error, retrying plain text:", r.text, flush=True)
            requests.post(url, data={
                "chat_id": CHAT_ID,
                "text": chunk,
                "disable_web_page_preview": True,
            }, timeout=20)

def gemini_batch_briefing(headlines_block, verse_text, verse_ref):
    print("Calling Gemini (single batched call for tech + verse)...", flush=True)
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"

    prompt = f"""You are a senior AI/data engineer mentoring a junior engineer over coffee before work. Output two parts separated by the EXACT delimiter on its own line: ===VERSE_REFLECTION===

PART 1 — TECH BRIEFING (output ONLY this, nothing else before it):

Item 1 — SKILL/CONCEPT DEEP DIVE (pick ONE, not a news item):
Choose one specific, currently relevant skill or concept strictly within AI or data engineering (e.g. a model architecture, an evaluation technique, a data pipeline pattern, a vector DB concept, an MLOps practice). Do NOT pick something generic or outdated (skip "what is machine learning" type basics).
Format exactly as:
*Skill Deep Dive: <Name>*
- What it means: <one precise sentence, no jargon left unexplained>
- Prerequisites: <2-4 specific skills/tools someone needs before this, comma-separated>
- Deep dive: <3-4 sentences on how it actually works technically, plus one concrete real-world example of it in use>

Items 2 & 3 — TECH NEWS:
From these headlines, select the 2 most substantively relevant to AI or data engineering (skip anything generic, promotional, or unrelated):
{headlines_block}

Format EACH selected headline exactly as:
*<Headline, shortened to under 12 words if needed>*
- WHAT: <1 sentence, factual, no speculation>
- WHY: <1-2 sentences — concrete engineering or career relevance, not vague hype>
- WHEN: <1 sentence — timeline, release stage, or urgency; say "ongoing" if no specific date>
- HOW: <1-2 sentences — the actual technical mechanism, not marketing language>

Formatting rules: Telegram Markdown only. Use single asterisks for bold, single underscores for italics. Never use asterisks or underscores inside a sentence for emphasis — only at field labels as shown above. No headers with #. No nested bullet lists.

===VERSE_REFLECTION===

PART 2 — VERSE REFLECTION (output ONLY this, nothing else):
Write exactly 2-3 sentences. Warm, grounding, practical — something a working professional can carry into their day. No preachy tone, no repeating the verse text itself, no generic filler like "have a great day."
Verse: "{verse_text}" ({verse_ref})
"""

    body = {"contents": [{"parts": [{"text": prompt}]}]}
    try:
        r = requests.post(url, json=body, timeout=30)
        raw = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        if "===VERSE_REFLECTION===" in raw:
            tech_part, verse_part = raw.split("===VERSE_REFLECTION===", 1)
            return tech_part.strip(), verse_part.strip()
        return raw, "(reflection unavailable today)"
    except Exception as e:
        print("Gemini batch error:", e, flush=True)
        return "(briefing unavailable today)", "(reflection unavailable today)"

def get_tech_news():
    print("Fetching tech news...", flush=True)
    try:
        r = requests.get("https://newsapi.org/v2/everything", params={
            "q": '("artificial intelligence" OR "data engineering" OR "full stack" OR LLM OR Kubernetes OR SQL)',
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": 6,
            "apiKey": NEWSAPI_KEY,
        }, timeout=20).json()
        return r.get("articles", [])
    except Exception as e:
        print("Tech news error:", e, flush=True)
        return []

def get_india_and_tn_news():
    print("Fetching India & Tamil Nadu news...", flush=True)
    india_articles = []
    tn_articles = []
    try:
        r_in = requests.get("https://newsapi.org/v2/everything", params={
            "q": "(India AND (economy OR technology OR policy OR infrastructure OR markets))",
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": 6,
            "apiKey": NEWSAPI_KEY,
        }, timeout=20).json()
        india_articles = r_in.get("articles", [])[:4]
    except Exception as e:
        print("India news error:", e, flush=True)

    try:
        r_tn = requests.get("https://newsapi.org/v2/everything", params={
            "q": '("Tamil Nadu" OR Chennai)',
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": 6,
            "apiKey": NEWSAPI_KEY,
        }, timeout=20).json()
        tn_articles = r_tn.get("articles", [])[:4]
    except Exception as e:
        print("TN news error:", e, flush=True)

    return india_articles, tn_articles

def get_verse():
    return random.choice(VERSES)

def get_jobs():
    print("Fetching job matches (Chennai & Bengaluru)...", flush=True)
    cities = ["Chennai, Tamil Nadu, India", "Bengaluru, Karnataka, India"]
    all_jobs = []

    for city in cities:
        try:
            r = requests.get("https://serpapi.com/search", params={
                "engine": "google_jobs",
                "q": "AI full stack engineer",
                "location": city,
                "api_key": SERPAPI_KEY,
            }, timeout=20).json()
            for j in r.get("jobs_results", []):
                link = ""
                apply_opts = j.get("apply_options", [])
                if apply_opts:
                    link = apply_opts[0].get("link", "")
                all_jobs.append({
                    "title": clean_line(j.get("title", "")),
                    "company": clean_line(j.get("company_name", "")),
                    "location": city.split(",")[0],
                    "link": link,
                    "desc": clean_line(j.get("description", ""))[:150],
                })
        except Exception as e:
            print(f"Jobs error ({city}):", e, flush=True)

    seen = set()
    deduped = []
    for j in all_jobs:
        key = (j["title"], j["company"])
        if key not in seen:
            seen.add(key)
            deduped.append(j)

    return deduped[:5]

def reminders():
    out = []
    if now_ist.weekday() == 4:  # Friday
        out.append("📋 It's Friday — fill your timesheet!")
    if now_ist.day == 14:
        out.append("📑 It's the 14th — time to regularize attendance.")
    return out

def build_message():
    msg = f"☀️ *Morning Briefing — {now_ist.strftime('%d %b %Y')}*\n\n"

    articles = get_tech_news()
    headlines_block = "\n".join(
        f"- {clean_line(a.get('title', ''))}: {clean_line(a.get('description', ''))[:180]}"
        for a in articles[:5]
    )

    v = get_verse()
    tech_section, verse_reflection = gemini_batch_briefing(headlines_block, v["text"], v["ref"])

    msg += "🧠 *Morning Tech & Skill Briefing:*\n\n"
    msg += tech_section + "\n"

    if articles:
        msg += "\n🔗 *Source Links:*\n"
        for a in articles[:3]:
            msg += f"• {clean_line(a.get('title', 'Article'))} — {a.get('url', '')}\n"

    india_articles, tn_articles = get_india_and_tn_news()
    msg += "\n🇮🇳 *India Highlights:*\n"
    if not india_articles:
        msg += "• No major India items returned today.\n"
    for a in india_articles:
        msg += f"• {clean_line(a.get('title', 'No title'))} — {a.get('url', '')}\n"

    msg += "\n🌴 *Tamil Nadu & Chennai:*\n"
    if not tn_articles:
        msg += "• No local TN/Chennai items returned today.\n"
    for a in tn_articles:
        msg += f"• {clean_line(a.get('title', 'No title'))} — {a.get('url', '')}\n"

    msg += f"\n📖 *Verse of the Day:*\n_{v['text']}_ — {v['ref']}\n"
    msg += f"💭 {clean_line(verse_reflection)}\n"

    r = reminders()
    if r:
        msg += "\n⏰ *Reminders:*\n" + "\n".join(r) + "\n"

    msg += "\n💼 *Job Matches (Chennai & Bengaluru):*\n"
    jobs = get_jobs()
    if not jobs:
        msg += "• No matching openings returned today.\n"
    for j in jobs:
        msg += f"• *{j['title']}* at {j['company']} ({j['location']})\n"
        if j["desc"]:
            msg += f"  {j['desc']}...\n"
        if j["link"]:
            msg += f"  🔗 {j['link']}\n"
        msg += "\n"

    return msg

if __name__ == "__main__":
    send_telegram(build_message())
    print("Morning briefing finished.", flush=True)
