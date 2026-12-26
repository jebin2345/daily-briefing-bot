import os
import requests
from datetime import datetime, timezone, timedelta

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

GEMINI_MODEL = "gemini-3.8-flash"
IST = timezone(timedelta(hours=5, minutes=30))
now_ist = datetime.now(IST)

def send_telegram(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    r = requests.post(url, data={
        "chat_id": CHAT_ID,
        "text": text,
        "parse_mode": "Markdown",
    })
    if not r.ok:
        print("Telegram Markdown error, retrying plain text:", r.text)
        requests.post(url, data={
            "chat_id": CHAT_ID,
            "text": text,
        })

def gemini_explain(prompt):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    body = {"contents": [{"parts": [{"text": prompt}]}]}
    r = requests.post(url, json=body)
    try:
        return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (KeyError, IndexError):
        print("Gemini error:", r.text)
        return "(unavailable today)"

def get_quote():
    r = requests.get("https://zenquotes.io/api/random").json()
    return r[0]

def build_message():
    msg = f"🌆 *Evening Tech Byte — {now_ist.strftime('%d %b %Y')}*\n\n"
    term_prompt = """Pick ONE genuinely important, currently relevant technical term or concept in AI or data engineering — something a working full-stack/AI engineer should actually know about right now, not something basic or outdated.

Format your answer exactly as:
TERM: <the term>
EXPLANATION: <explain it like a senior engineer teaching a colleague — what it is, why it's relevant now, and one practical example. Under 150 words total.>"""
    msg += gemini_explain(term_prompt) + "\n\n"

    q = get_quote()
    msg += f"💭 _{q['q']}_\n— {q['a']}"
    return msg

if __name__ == "__main__":
    send_telegram(build_message())
