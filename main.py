import argparse
import json
import os
import re
from datetime import datetime, timezone, timedelta
from config import req
import meta_api, notify, rules, report
from scorer import score_lead
from sheets import (open_sheet, tab, append, LEADS_H, INSIGHTS_H, ALERTS_H)


def norm_phone(p):
    d = re.sub(r"\D", "", str(p))
    return d[-10:] if d else ""


def get_form_ids():
    """Page ke saare lead forms (naye campaigns ke bhi). Na mile to FORM_ID secret (comma separated) use hota hai."""
    ids = []
    try:
        ids = meta_api.list_forms(req("META_TOKEN"), req("PAGE_ID"))
    except Exception as e:
        print(f"Forms auto-list nahi hui, FORM_ID use karunga: {str(e)[:200]}")
    for x in os.environ.get("FORM_ID", "").split(","):
        x = x.strip()
        if x and x != "0":
            ids.append(x)
    ids = list(dict.fromkeys(ids))
    if not ids:
        raise SystemExit("Koi lead form nahi mila. FORM_ID secret set karo.")
    return ids


def run_leads(sh):
    ws = tab(sh, "Leads", LEADS_H)
    rows = ws.get_all_records()
    seen_ids = {str(r["lead_id"]) for r in rows}
    seen_phones = {norm_phone(r["phone"]) for r in rows if r["phone"]}
    now = datetime.now(timezone.utc)

    all_leads = []
    for fid in get_form_ids():
        all_leads += meta_api.fetch_leads(req("META_TOKEN"), req("PAGE_ID"), fid)
    for lead in sorted(all_leads, key=lambda x: x["created_time"]):
        if lead["id"] in seen_ids:
            continue
        ph = norm_phone(lead["phone"])
        if ph and ph in seen_phones:
            score, reason = "DUPLICATE", "Same phone pehle aa chuka hai"
        else:
            try:
                score, reason = score_lead(lead)
            except Exception as e:
                score, reason = "UNSCORED", f"Scoring error: {type(e).__name__}"
        append(ws, [lead["id"], lead["created_time"], lead["campaign"], lead["ad"], lead["name"], lead["phone"], lead["email"],
                    json.dumps(lead["answers"], ensure_ascii=False), score, reason, "", "", ""])
        seen_ids.add(lead["id"])
        if ph:
            seen_phones.add(ph)
        created = datetime.strptime(lead["created_time"], "%Y-%m-%dT%H:%M:%S%z")
        if score == "HOT" and now - created < timedelta(hours=24):
            notify.send(f"HOT lead\n{lead['name']}\n{lead['phone']}\n{reason}\n"
                        f"{json.dumps(lead['answers'], ensure_ascii=False)}")


def run_insights(sh):
    token, acc = req("META_TOKEN"), req("AD_ACCOUNT_ID")
    d7 = meta_api.fetch_insights(token, acc, "last_7d")
    today = meta_api.fetch_insights(token, acc, "today")
    status = meta_api.fetch_ad_status(token, acc)
    ts = datetime.now(timezone.utc).isoformat()

    ws = tab(sh, "Insights", INSIGHTS_H)
    for r in d7:
        append(ws, [ts, r["ad_id"], r["campaign_name"], r["ad_name"], r["spend"], r["impressions"], r["ctr"],
                    r["cpc"], r["frequency"], r["leads"], r["cpl"], status.get(r["ad_id"], "")])

    aws = tab(sh, "Alerts", ALERTS_H)
    sent = {str(r["key"]) for r in aws.get_all_records()}
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    for rule, ad_id, msg in rules.check(d7, status, sum(x["spend"] for x in today)):
        key = f"{day}|{ad_id}|{rule}"
        if key in sent:
            continue
        notify.send("Meta Ads alert\n" + msg)
        append(aws, [key, ts, msg])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["leads", "insights", "report"])
    mode = ap.parse_args().mode
    sh = open_sheet()
    {"leads": run_leads, "insights": run_insights, "report": report.run}[mode](sh)
