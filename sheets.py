"""Google Sheets access shared by both apps (service account from st.secrets)."""
import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import gspread
import streamlit as st

TZ = ZoneInfo("Asia/Kolkata")
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def service_account_info():
    """The Google key: either the whole JSON file pasted into secrets as gcp_json,
    or a [gcp_service_account] section."""
    if "gcp_json" in st.secrets:
        return json.loads(st.secrets["gcp_json"])
    return dict(st.secrets["gcp_service_account"])


@st.cache_resource
def client():
    return gspread.service_account_from_dict(service_account_info())


@st.cache_resource
def _book(sheet_id):
    return client().open_by_key(sheet_id)


_ws_cache = {}


def worksheet(sheet_id, name, create):
    """Return worksheet `name`; if it doesn't exist, build it with create(spreadsheet)."""
    key = (sheet_id, name)
    if key not in _ws_cache:
        sh = _book(sheet_id)
        try:
            ws = sh.worksheet(name)
        except gspread.WorksheetNotFound:
            ws = create(sh)
        _ws_cache[key] = ws
    return _ws_cache[key]


def reset():
    """After an error, look sheets up again next time."""
    _ws_cache.clear()
    try:
        _book.clear()
    except Exception:
        pass


def read_all(ws, width):
    """All rows incl. header, raw values (numbers stay numbers), padded to `width`."""
    rows = ws.get_values(value_render_option="UNFORMATTED_VALUE")
    return [(list(r) + [""] * width)[:width] for r in rows]


def now():
    return datetime.now(TZ)


def serial_to_datetime(v):
    """Google Sheets date serial number -> datetime (for timestamps Sheets turned into dates)."""
    return datetime(1899, 12, 30) + timedelta(days=float(v))


def header_format(ws, ncols, rgb_hex):
    r, g, b = (int(rgb_hex[i:i + 2], 16) / 255 for i in (0, 2, 4))
    ws.format("A1:" + gspread.utils.rowcol_to_a1(1, ncols), {
        "textFormat": {"bold": True, "foregroundColor": {"red": 1, "green": 1, "blue": 1}},
        "backgroundColor": {"red": r, "green": g, "blue": b},
    })
    ws.freeze(rows=1)


def to_float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def to_int(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0
