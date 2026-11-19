import json
import gspread
from google.oauth2.service_account import Credentials
from config import req

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

LEADS_H = ["lead_id", "created_time", "campaign", "ad", "name", "phone", "email", "answers",
           "score", "reason", "called", "qualified", "notes"]
INSIGHTS_H = ["snapshot_time", "ad_id", "campaign_name", "ad_name", "spend", "impressions", "ctr",
              "cpc", "frequency", "leads", "cpl", "status"]
ALERTS_H = ["key", "time", "message"]
REPORTS_H = ["time", "report"]


def open_sheet():
    info = json.loads(req("GOOGLE_CREDS_JSON"))
    creds = Credentials.from_service_account_info(info, scopes=SCOPES)
    return gspread.authorize(creds).open_by_key(req("SHEET_ID"))


def tab(sh, name, headers):
    try:
        ws = sh.worksheet(name)
    except gspread.WorksheetNotFound:
        ws = sh.add_worksheet(name, rows=1000, cols=len(headers))
    if not ws.row_values(1):
        ws.append_row(headers)
    return ws


def append(ws, row):
    ws.append_row([str(x) for x in row], value_input_option="RAW")
