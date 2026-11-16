import json
from datetime import datetime, timezone, timedelta
import anthropic
from config import CLAUDE_MODEL, req
from meta_api import fetch_insights
from sheets import tab, append, LEADS_H, REPORTS_H
import notify

PROMPT = """Tum Xpanditor (web agency) ke Meta Ads analyst ho. Neeche data hai.
Hinglish mein, concise likho:
1) 5 line summary (spend, leads, CPL, lead quality)
2) Kya pause / scale / test karna chahiye (sirf SUGGESTION, tum kuch change nahi karte)
3) 3 naye hook ideas (website development, Instagram/WhatsApp sellers ke liye)

DATA:
{data}"""


def run(sh):
    token, acc = req("META_TOKEN"), req("AD_ACCOUNT_ID")
    d7 = fetch_insights(token, acc, "last_7d")
    today = fetch_insights(token, acc, "today")
    cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    scores = {}
    for r in tab(sh, "Leads", LEADS_H).get_all_records():
        try:
            t = datetime.strptime(str(r["created_time"]), "%Y-%m-%dT%H:%M:%S%z")
        except ValueError:
            continue
        if t >= cutoff:
            s = str(r["score"]) or "NA"
            scores[s] = scores.get(s, 0) + 1
    data = {"last_7d_ads": d7, "today_spend": round(sum(x["spend"] for x in today), 2),
            "lead_scores_7d": scores}
    msg = anthropic.Anthropic().messages.create(
        model=CLAUDE_MODEL, max_tokens=900,
        messages=[{"role": "user", "content": PROMPT.format(data=json.dumps(data, ensure_ascii=False))}],
    )
    text = msg.content[0].text
    append(tab(sh, "Reports", REPORTS_H), [datetime.now(timezone.utc).isoformat(), text])
    notify.send("Daily Meta Ads Report\n\n" + text)
