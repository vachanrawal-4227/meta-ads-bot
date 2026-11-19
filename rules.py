"""Sirf suggestions banata hai. Koi change Meta par nahi hota."""
from config import (NO_LEAD_SPEND, CPL_LIMIT, CPL_MIN_SPEND, MAX_FREQUENCY,
                    MIN_CTR, MIN_IMPRESSIONS, DAILY_SPEND_LIMIT)


def check(rows_7d, status, spend_today):
    """Returns list of (rule_id, ad_id, message)."""
    out = []
    for r in rows_7d:
        if status.get(r["ad_id"], "ACTIVE") != "ACTIVE":
            continue
        n = f'{r["campaign_name"]} / {r["ad_name"]}'
        if r["leads"] == 0 and r["spend"] >= NO_LEAD_SPEND:
            out.append(("nolead", r["ad_id"],
                        f"Ad '{n}': Rs {r['spend']:.0f} spend, 0 lead. Pause karna chahiye? (Ads Manager mein aap karo)"))
        if r["leads"] > 0 and r["cpl"] > CPL_LIMIT and r["spend"] >= CPL_MIN_SPEND:
            out.append(("highcpl", r["ad_id"],
                        f"Ad '{n}': CPL Rs {r['cpl']:.0f} (limit Rs {CPL_LIMIT:.0f}), spend Rs {r['spend']:.0f}."))
        if r["frequency"] > MAX_FREQUENCY:
            out.append(("freq", r["ad_id"],
                        f"Ad '{n}': frequency {r['frequency']:.2f}. Creative refresh chahiye."))
        if r["impressions"] >= MIN_IMPRESSIONS and r["ctr"] < MIN_CTR:
            out.append(("lowctr", r["ad_id"],
                        f"Ad '{n}': CTR {r['ctr']:.2f}%. Hook weak hai."))
    if spend_today > DAILY_SPEND_LIMIT:
        out.append(("dailyspend", "all", f"Aaj ka spend Rs {spend_today:.0f} (limit Rs {DAILY_SPEND_LIMIT:.0f})."))
    return out
