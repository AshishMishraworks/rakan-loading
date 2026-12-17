"""Sheet logic for Shutter Spring Weight Entry (port of Code2.gs)."""
import re

import streamlit as st

import sheets

SHEET_NAME = "Sheet1"
HEADERS = (["Timestamp", "Vendor Name", "Loading No.", "Size", "Total Boriya of Spring"]
           + ["Weight %d" % w for w in range(1, 51)]
           + ["Total Weight", "Bilti Photo", "Manual Loading Photo", "Vehicle No. Photo"])
WIDTH = len(HEADERS)  # 59

SIZES = [
    "2 X 12", "2 X 15", "2 X 16", "2 X 18", "2 X 20",
    "2 X 12 c", "2 X 15 c", "2 X 16 c", "2 X 18 c", "2 X 20 c",
    "3 X 12", "3 X 13", "3 X 15", "3 X 18",
    "3 X 12 B", "3 X 13 B", "3 X 15 B", "3 X 18 B",
    "4 X 10", "4 X 12", "4 X 15", "4 X 18",
    "5 X 10", "5 X 11", "5 X 12",
    "0 X 18", "0 X 20", "0 X 22", "0 X 24",
    "0 X 18 TATA", "0 X 20 TATA", "0 X 22 TATA", "0 X 24 TATA",
    "2 X 12 TATA", "2 X 13 TATA", "2 X 15 TATA", "2 X 16 TATA",
    "2 X 18 TATA", "2 X 20 TATA",
]


def _sheet_id():
    return st.secrets.get("spring_sheet_id", "19AcDa3AinwaNrVXL0Sc69mResmLKsVrT5FsmV42FejQ")


def _ws():
    def create(sh):
        ws = sh.add_worksheet(SHEET_NAME, rows=1000, cols=WIDTH)
        ws.append_row(HEADERS, value_input_option="RAW")
        sheets.header_format(ws, WIDTH, "1a3a5c")
        return ws
    return sheets.worksheet(_sheet_id(), SHEET_NAME, create)


def timestamp():
    d = sheets.now()
    return "%d/%d/%d %02d:%02d:%02d" % (d.day, d.month, d.year, d.hour, d.minute, d.second)


def build_row(e, urls):
    row = [e["timestamp"], e["vendorName"], e["loadingNo"], e["size"], int(e["boriya"])]
    w = list(e.get("weights") or [])
    for i in range(50):
        v = sheets.to_float(w[i]) if i < len(w) and w[i] not in ("", None) else None
        row.append(v if v is not None else "")
    row.append(round(float(e.get("totalWeight") or 0), 2))
    row.extend(urls)
    return row


def save_entries(entries, urls):
    """One row per size; all sizes of a loading share the same photo links."""
    try:
        rows = [build_row(e, urls) for e in entries]
        _ws().append_rows(rows, value_input_option="RAW", table_range="A1")
    except Exception:
        sheets.reset()
        raise
    finally:
        _rows.clear()


def update_entry(row_index, e, urls):
    try:
        _ws().update(values=[build_row(e, urls)], range_name="A%d" % row_index,
                     value_input_option="RAW")
    except Exception:
        sheets.reset()
        raise
    finally:
        _rows.clear()


@st.cache_data(ttl=60, show_spinner="Loading entries…")
def _rows(sheet_id):
    return sheets.read_all(_ws(), WIDTH)


def clear_cache():
    _rows.clear()


def today_entries():
    rows = _rows(_sheet_id())
    today = sheets.now().date()
    out = []
    for i, row in enumerate(rows[1:], start=1):
        cell = row[0]
        if cell in ("", None):
            continue
        if isinstance(cell, (int, float)):
            dt = sheets.serial_to_datetime(cell)
            ts, d = dt.strftime("%-d/%-m/%Y %H:%M:%S"), dt.date()
        else:
            ts = str(cell)
            m = re.match(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})", ts)
            if not m:
                continue
            try:
                d = today.replace(year=int(m.group(3)), month=int(m.group(2)), day=int(m.group(1)))
            except ValueError:
                continue
        if d != today:
            continue
        out.append({
            "rowIndex": i + 1,
            "timestamp": ts,
            "vendorName": str(row[1]).strip(),
            "loadingNo": str(row[2]),
            "size": str(row[3]),
            "boriya": sheets.to_int(row[4]),
            "weights": [row[w] for w in range(5, 55)],
            "totalWeight": sheets.to_float(row[55]) or 0.0,
            "biltiUrl": str(row[56]),
            "manualUrl": str(row[57]),
            "vehicleUrl": str(row[58]),
        })
    out.reverse()
    return out
