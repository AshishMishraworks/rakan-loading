"""Sheet logic for GI Loading / Wire Product Entry (port of Code.gs)."""
import re

import streamlit as st

import sheets

SHEET_NAME = "Sheet6"
SIZES_SHEET = "Settings"
HEADERS = [
    "Timestamp", "Party Name", "Product", "BW Size", "No of Bundles",
    "Bundle Details (Weight per Bundle | Total Weight)", "Grand Total Weight (kg)",
    "CL Item No", "CL Size", "Gauge", "Height Unit", "Height Number",
    "Length", "Weight (kg)", "Bundle", "Driver Receiving Received?",
]
WIDTH = len(HEADERS)  # 16
NUMERIC_COLS = {4, 6, 7, 11, 13, 14}
SIZE_TYPES = {"bwSize": "Barbed Wire Size", "clSize": "CL Size",
              "clGauge": "Gauge", "clLength": "Length"}
HEIGHT_UNITS = ["ft.", "mtr.", "mm."]
DEFAULT_SIZES = [
    ["bwSize", "12x12"], ["bwSize", "14x14"],
    ["clSize", "2X2"], ["clSize", "2.5X2.5"], ["clSize", "3X3"], ["clSize", "4X4"],
    ["clGauge", "8"], ["clGauge", "10"], ["clGauge", "12"],
    ["clLength", "15 mtrs."], ["clLength", "20 mtrs."], ["clLength", "25 mtrs."],
]


def _sheet_id():
    sid = st.secrets.get("wire_sheet_id", "")
    if not sid:
        st.error("wire_sheet_id is missing in the app's Secrets.")
        st.stop()
    return sid


def _main_ws():
    def create(sh):
        ws = sh.add_worksheet(SHEET_NAME, rows=1000, cols=WIDTH)
        ws.append_row(HEADERS, value_input_option="RAW")
        sheets.header_format(ws, WIDTH, "185FA5")
        return ws
    return sheets.worksheet(_sheet_id(), SHEET_NAME, create)


def _sizes_ws():
    def create(sh):
        ws = sh.add_worksheet(SIZES_SHEET, rows=200, cols=2)
        ws.append_rows([["Type", "Value"]] + DEFAULT_SIZES, value_input_option="RAW",
                       table_range="A1")
        sheets.header_format(ws, 2, "185FA5")
        return ws
    return sheets.worksheet(_sheet_id(), SIZES_SHEET, create)


def timestamp():
    d = sheets.now()
    return "%02d-%s-%d %02d:%02d:%02d" % (d.day, sheets.MONTHS[d.month - 1], d.year,
                                          d.hour, d.minute, d.second)


def _s(v):
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


# ── SIZES ──────────────────────────────────────────────────────────
@st.cache_data(ttl=300, show_spinner=False)
def _sizes(sheet_id):
    out = {k: [] for k in SIZE_TYPES}
    for r in sheets.read_all(_sizes_ws(), 2)[1:]:
        t, v = _s(r[0]), _s(r[1])
        if v and t in out and v not in out[t]:
            out[t].append(v)
    return out


def get_sizes():
    return _sizes(_sheet_id())


def add_size(type_, value):
    """Returns (ok, message)."""
    value = (value or "").strip()
    if not value:
        return False, "Enter a value."
    if type_ not in SIZE_TYPES:
        return False, "Invalid type."
    if value.lower() in (v.lower() for v in get_sizes()[type_]):
        return False, "Size already exists."
    _sizes_ws().append_row([type_, value], value_input_option="RAW", table_range="A1")
    _sizes.clear()
    return True, "'%s' added!" % value


# ── ENTRIES ────────────────────────────────────────────────────────
def clean_row(row):
    """Column A stays text; numeric columns are stored as numbers."""
    row = (list(row) + [""] * WIDTH)[:WIDTH]
    out = []
    for i, v in enumerate(row):
        if v is None or (isinstance(v, float) and v != v):  # None / NaN
            v = ""
        if i == 0:
            v = str(v)
        elif i in NUMERIC_COLS and isinstance(v, str) and re.fullmatch(r"-?\d+(\.\d+)?", v.strip()):
            v = float(v) if "." in v else int(v)
        out.append(v)
    return out


def save_rows(rows):
    try:
        _main_ws().append_rows([clean_row(r) for r in rows], value_input_option="RAW",
                               table_range="A1")
    except Exception:
        sheets.reset()
        raise
    finally:
        _rows.clear()


def update_row(row_index, row):
    """row_index = position among data rows (0 = first row under the header)."""
    try:
        _main_ws().update(values=[clean_row(row)], range_name="A%d" % (row_index + 2),
                          value_input_option="RAW")
    except Exception:
        sheets.reset()
        raise
    finally:
        _rows.clear()


def delete_row(row_index):
    try:
        _main_ws().delete_rows(row_index + 2)
    except Exception:
        sheets.reset()
        raise
    finally:
        _rows.clear()


@st.cache_data(ttl=60, show_spinner="Loading entries…")
def _rows(sheet_id):
    rows = sheets.read_all(_main_ws(), WIDTH)[1:]
    for r in rows:
        if isinstance(r[0], (int, float)):  # a timestamp Sheets turned into a date
            d = sheets.serial_to_datetime(r[0])
            r[0] = "%02d-%s-%d %02d:%02d:%02d" % (d.day, sheets.MONTHS[d.month - 1], d.year,
                                                  d.hour, d.minute, d.second)
    return rows


def clear_cache():
    _rows.clear()


def all_entries():
    return _rows(_sheet_id())


def today_entries():
    """Same matching as Code.gs: every timestamp style used so far."""
    t = sheets.now()
    dd, mm, mon, yyyy = t.day, t.month, sheets.MONTHS[t.month - 1], t.year
    yy = str(yyyy)[-2:]
    prefixes = ("%02d-%s-%d" % (dd, mon, yyyy), "%d-%s-%d" % (dd, mon, yyyy),
                "%02d-%s-%s" % (dd, mon, yy), "%d-%s-%s" % (dd, mon, yy),
                "%02d/%02d/%d" % (mm, dd, yyyy), "%d/%d/%d" % (mm, dd, yyyy))
    return [{"rowIndex": i, "data": r} for i, r in enumerate(all_entries())
            if str(r[0]).strip().startswith(prefixes)]
