import os

def req(name):
    v = os.environ.get(name)
    if not v:
        raise SystemExit(f"Missing env var: {name}")
    return v

GRAPH_VERSION = os.environ.get("GRAPH_VERSION", "v23.0")   # Meta ka latest version check kar lena
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")

# Alert thresholds (INR) - 1-2 hafte baad apne data ke hisaab se tune karna
NO_LEAD_SPEND = float(os.environ.get("NO_LEAD_SPEND", 1500))
CPL_LIMIT = float(os.environ.get("CPL_LIMIT", 1000))
CPL_MIN_SPEND = float(os.environ.get("CPL_MIN_SPEND", 2000))
MAX_FREQUENCY = float(os.environ.get("MAX_FREQUENCY", 2.5))
MIN_CTR = float(os.environ.get("MIN_CTR", 0.7))          # percent
MIN_IMPRESSIONS = int(os.environ.get("MIN_IMPRESSIONS", 1000))
DAILY_SPEND_LIMIT = float(os.environ.get("DAILY_SPEND_LIMIT", 1100))
