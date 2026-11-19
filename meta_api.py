"""READ-ONLY Meta API calls. Is file mein koi POST/DELETE/update nahi hai."""
import requests
from config import GRAPH_VERSION

BASE = f"https://graph.facebook.com/{GRAPH_VERSION}"


def _get(path, token, params=None):
    p = dict(params or {})
    p["access_token"] = token
    r = requests.get(f"{BASE}/{path}", params=p, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"Meta API {r.status_code} on {path}: {r.text[:400]}")
    return r.json()


def _paginate(path, token, params):
    data = _get(path, token, params)
    while True:
        yield from data.get("data", [])
        nxt = data.get("paging", {}).get("next")
        if not nxt:
            break
        r = requests.get(nxt, timeout=60)
        if r.status_code != 200:
            raise RuntimeError(f"Meta API paging error {r.status_code}")
        data = r.json()


def _pick(answers, keys):
    for k, v in answers.items():
        if any(s in k.lower() for s in keys):
            return v
    return ""


def get_page_token(token, page_id):
    try:
        return _get(page_id, token, {"fields": "access_token"})["access_token"]
    except Exception:
        return token


def list_forms(token, page_id):
    ptoken = get_page_token(token, page_id)
    return [f["id"] for f in _paginate(f"{page_id}/leadgen_forms", ptoken,
                                       {"fields": "id,name", "limit": 100})]


def fetch_leads(token, page_id, form_id):
    ptoken = get_page_token(token, page_id)
    out = []
    for item in _paginate(f"{form_id}/leads", ptoken,
                          {"fields": "id,created_time,field_data,campaign_name,ad_name",
                           "limit": 100}):
        answers = {f["name"]: ", ".join(f.get("values", [])) for f in item.get("field_data", [])}
        out.append({
            "id": item["id"],
            "created_time": item["created_time"],
            "campaign": item.get("campaign_name", ""),
            "ad": item.get("ad_name", ""),
            "name": _pick(answers, ["full_name", "name"]),
            "phone": _pick(answers, ["phone"]),
            "email": _pick(answers, ["email"]),
            "answers": answers,
        })
    return sorted(out, key=lambda x: x["created_time"])


def _lead_count(actions):
    d = {a["action_type"]: float(a["value"]) for a in (actions or [])}
    return int(d.get("lead", d.get("onsite_conversion.lead_grouped", 0)))


def fetch_insights(token, account_id, preset):
    acc = account_id.replace("act_", "")
    fields = "ad_id,ad_name,campaign_name,adset_name,spend,impressions,reach,ctr,cpc,frequency,actions"
    rows = []
    for r in _paginate(f"act_{acc}/insights", token,
                       {"level": "ad", "fields": fields, "date_preset": preset, "limit": 200}):
        spend = float(r.get("spend", 0))
        leads = _lead_count(r.get("actions"))
        rows.append({
            "ad_id": r["ad_id"],
            "ad_name": r.get("ad_name", ""),
            "campaign_name": r.get("campaign_name", ""),
            "spend": spend,
            "impressions": int(r.get("impressions", 0)),
            "ctr": float(r.get("ctr", 0)),
            "cpc": float(r.get("cpc", 0) or 0),
            "frequency": float(r.get("frequency", 0)),
            "leads": leads,
            "cpl": round(spend / leads, 2) if leads else 0,
        })
    return rows


def fetch_ad_status(token, account_id):
    acc = account_id.replace("act_", "")
    return {a["id"]: a.get("effective_status", "") for a in
            _paginate(f"act_{acc}/ads", token, {"fields": "id,effective_status", "limit": 200})}
