import os
import re
import requests
from datetime import datetime, timezone, timedelta

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

GEMINI_MODEL = "gemini-3.8-flash"
IST = timezone(timedelta(hours=5, minutes=30))
now_ist = datetime.now(IST)

def clean_line(text):
    if not text:
        return ""
    return re.sub(r"\s+", " ", str(text)).strip()

def send_telegram(text):
    print("Sending evening briefing to Telegram...", flush=True)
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

def gemini_evening_briefing():
    print("Calling Gemini for evening tech term...", flush=True)
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"

    prompt = """You are a senior AI/data engineer sharing one sharp insight with a colleague at the end of the workday.

Pick ONE specific, currently relevant trending term or concept strictly within AI or data engineering — something actively being discussed in engineering circles right now, not a textbook basic and not something already stale. Favor concrete technical terms (an architecture, a technique, a tool pattern, an infra approach) over buzzwords.

Format your entire response EXACTLY as:
*Trending: <Term>*
- What it is: <1-2 sentences, precise, no hand-waving>
- Why it's relevant now: <1-2 sentences — what's driving the current relevance>
- Practical example: <1 concrete, specific example of it being used — a real scenario, not abstract>

Formatting rules: Telegram Markdown only. Single asterisks for bold, single underscores for italics, only at the labels shown. No headers, no nested lists. Keep the entire response under 150 words."""

    body = {"contents": [{"parts": [{"text": prompt}]}]}
    try:
        r = requests.post(url, json=body, timeout=30)
        return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception as e:
        print("Gemini error:", e, flush=True)
        return "(trending term unavailable today)"

def get_quote():
    print("Fetching daily quote...", flush=True)
    try:
        r = requests.get("https://zenquotes.io/api/random", timeout=20).json()
        return r[0]
    except Exception as e:
        print("Quote error:", e, flush=True)
        return {"q": "Consistency compounds quietly over time.", "a": "Unknown"}

def build_message():
    msg = f"🌆 *Evening Tech Byte — {now_ist.strftime('%d %b %Y')}*\n\n"
    msg += gemini_evening_briefing() + "\n\n"

    q = get_quote()
    msg += f"💭 _{clean_line(q.get('q', ''))}_\n— {clean_line(q.get('a', ''))}"
    return msg

if __name__ == "__main__":
    send_telegram(build_message())
    print("Evening briefing finished.", flush=True)
