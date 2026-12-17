"""GI Loading Entry (Wire Product Entry) — Streamlit version of Index.html."""
import numpy as np
import pandas as pd
import streamlit as st

import auth, sheets
import wire_data as wd

ss = st.session_state
st.markdown("<h2 style='color:#185FA5;margin-bottom:0'>GI Loading Entry</h2>", unsafe_allow_html=True)

# Sign-in is off. To turn it back on, add  wire_require_login = true  to Secrets.
if st.secrets.get("wire_require_login", False):
    auth.require_login()

ss.setdefault("w_pending", [])   # items waiting for "Save All"
ss.setdefault("w_v", 0)          # bump -> entry form resets (party name kept)
ss.setdefault("w_pv", 0)         # bump -> party name resets
if ss.get("w_flash"):
    kind, msg = ss.pop("w_flash")
    (st.success if kind == "ok" else st.error)(msg)

try:
    SIZES = wd.get_sizes()
except Exception as ex:
    sheets.reset()
    st.error("Could not read the Settings sheet: %s" % ex)
    st.stop()

v = ss.w_v


def driver_badge(val):
    return {"Yes": "✅ Yes", "No": "❌ No"}.get(str(val), "—")


def fmt(x):
    if isinstance(x, float) and x.is_integer():
        return str(int(x))
    return "" if x is None else str(x)


# ═══ STEP 1 — ENTRY FORM ═══
with st.container(border=True):
    st.markdown("**STEP 1 — FILL ENTRY DETAILS**" +
                ("  · `%d in list`" % len(ss.w_pending) if ss.w_pending else ""))
    c1, c2 = st.columns(2)
    c1.text_input("Timestamp", wd.timestamp(), disabled=True,
                  help="The exact time is taken when you click Add to List.")
    party = c2.text_input("Party Name *", key="w_party_%d" % ss.w_pv, placeholder="Enter party name")

    c1, c2 = st.columns([3, 1])
    product = c1.pills("Product *", ["Barbed Wire", "Chain Link"], key="w_product_%d" % v)
    with c2.popover("＋ Add size option"):
        t = st.selectbox("Type", list(wd.SIZE_TYPES), format_func=wd.SIZE_TYPES.get, key="qa_type")
        val = st.text_input("New value", placeholder="e.g. 16x16 or 5X5", key="qa_val")
        if st.button("Add", key="qa_btn"):
            try:
                ok, msg = wd.add_size(t, val)
                (st.success if ok else st.error)(("✓ " if ok else "✗ ") + msg)
                if ok:
                    st.rerun()
            except Exception as ex:
                sheets.reset()
                st.error("Failed: %s" % ex)

    bw_size, n_bundles, bundles_df, cl_df = None, 0, None, None
    if product == "Barbed Wire":
        st.markdown(":green-background[Barbed Wire Details]")
        if SIZES["bwSize"]:
            bw_size = st.pills("Barbed Wire Size *", SIZES["bwSize"], key="w_bw_%d" % v)
        else:
            st.caption("No sizes yet — use ＋ Add size option")
        n_bundles = st.number_input("No. of Bundles *", 0, 2000, 0, key="w_n_%d" % v)
        if n_bundles:
            st.caption("One row per bundle (up to %d). Add or delete rows in the table." % n_bundles)
            start = pd.DataFrame({"Weight per Bundle (kg)": np.full(n_bundles, np.nan),
                                  "Total Weight (kg)": np.full(n_bundles, np.nan)})
            bundles_df = st.data_editor(
                start, num_rows="dynamic", use_container_width=True, hide_index=False,
                key="w_bdl_%d_%d" % (v, n_bundles),
                column_config={c: st.column_config.NumberColumn(c, min_value=0.0, step=0.01, format="%.2f")
                               for c in start.columns})
            grand = float(bundles_df["Total Weight (kg)"].fillna(0).sum())
            st.markdown("**Grand Total: %.2f kg**" % grand)

    elif product == "Chain Link":
        st.markdown(":blue-background[Chain Link Details] — one row per CL item")
        start = pd.DataFrame([{"CL Size": None, "Gauge": None, "Height Unit": None,
                               "Height (Number)": None, "Length": None, "Weight (kg)": None,
                               "No. of Bundles": None}])
        cl_df = st.data_editor(
            start, num_rows="dynamic", use_container_width=True, key="w_cl_%d" % v,
            column_config={
                "CL Size": st.column_config.SelectboxColumn(options=SIZES["clSize"], required=True),
                "Gauge": st.column_config.SelectboxColumn(options=SIZES["clGauge"], required=True),
                "Height Unit": st.column_config.SelectboxColumn(options=wd.HEIGHT_UNITS, required=True),
                "Height (Number)": st.column_config.NumberColumn(min_value=0.0, step=0.01),
                "Length": st.column_config.SelectboxColumn(options=SIZES["clLength"], required=True),
                "Weight (kg)": st.column_config.NumberColumn(min_value=0.0, step=0.01),
                "No. of Bundles": st.column_config.NumberColumn(min_value=1, step=1),
            })

    driver = None
    if product:
        driver = st.radio("🚛 Driver Receiving Received? *", ["Yes", "No"], index=None,
                          horizontal=True, key="w_dr_%d" % v)

    if st.button("＋ Add to List", type="primary"):
        err = None
        if not party.strip():
            err = "Please enter Party Name."
        elif not product:
            err = "Please select a Product."
        elif not driver:
            err = "Driver Receiving Received? is mandatory — please select Yes or No."
        elif product == "Barbed Wire":
            rows = [] if bundles_df is None else bundles_df.to_dict("records")
            if not bw_size:
                err = "Please select a Barbed Wire size."
            elif n_bundles < 1:
                err = "Please enter No. of Bundles."
            elif not rows:
                err = "Please add at least one bundle row."
            elif len(rows) > n_bundles:
                err = "%d bundle rows but No. of Bundles is %d." % (len(rows), n_bundles)
            else:
                for i, r in enumerate(rows):
                    if pd.isna(r["Weight per Bundle (kg)"]):
                        err = "Please enter weight for bundle row %d." % (i + 1)
                        break
            if not err:
                bundles = [{"weightPerBundle": fmt(r["Weight per Bundle (kg)"]),
                            "totalWeight": "" if pd.isna(r["Total Weight (kg)"]) else fmt(r["Total Weight (kg)"])}
                           for r in rows]
                gt = sum(float(b["totalWeight"] or 0) for b in bundles)
                ss.w_pending.append({"ts": wd.timestamp(), "party": party.strip(), "product": product,
                                     "bwSize": bw_size, "noOfBundles": n_bundles, "bundles": bundles,
                                     "grandTotal": "%.2f" % gt, "driverReceived": driver})
                ss.w_flash = ("ok", "Added BW [%s] to list!" % bw_size)
        else:
            items = []
            for i, r in enumerate(cl_df.dropna(how="all").to_dict("records")):
                if any(pd.isna(r[k]) or r[k] in ("", None) for k in
                       ["CL Size", "Gauge", "Height Unit", "Height (Number)", "Length", "Weight (kg)"]):
                    err = "Please fill all CL fields (row %d)." % (i + 1)
                    break
                if pd.isna(r["No. of Bundles"]) or int(r["No. of Bundles"]) < 1:
                    err = "Please enter No. of Bundles for each CL item (row %d)." % (i + 1)
                    break
                items.append({"clSize": r["CL Size"], "gauge": r["Gauge"], "heightUnit": r["Height Unit"],
                              "heightNum": fmt(float(r["Height (Number)"])), "length": r["Length"],
                              "weight": fmt(float(r["Weight (kg)"])), "bundles": str(int(r["No. of Bundles"]))})
            if not err and not items:
                err = "Please add at least one CL item."
            if not err:
                ss.w_pending.append({"ts": wd.timestamp(), "party": party.strip(), "product": product,
                                     "clItems": items, "driverReceived": driver})
                ss.w_flash = ("ok", "Added Chain Link (%d item%s) to list!" % (len(items), "s" if len(items) > 1 else ""))
        if err:
            st.error(err)
        else:
            ss.w_v += 1
            st.rerun()

# ═══ STEP 2 — PENDING LIST ═══
if ss.w_pending:
    with st.container(border=True):
        total = 0.0
        st.markdown("**STEP 2 — REVIEW & SAVE ALL**")
        for i, it in enumerate(list(ss.w_pending)):
            if it["product"] == "Barbed Wire":
                wt = float(it["grandTotal"])
                desc = "Size **%s** · Bundles %d" % (it["bwSize"], it["noOfBundles"])
            else:
                wt = sum(float(c["weight"] or 0) for c in it["clItems"])
                desc = "<br>".join("Item %d: %s G%s %s%s %s" % (j + 1, c["clSize"], c["gauge"], c["heightNum"],
                                                                 c["heightUnit"], c["length"])
                                   for j, c in enumerate(it["clItems"]))
            total += wt
            c = st.columns([0.4, 2, 1.4, 3, 1.4, 1, 0.6])
            c[0].write(i + 1)
            c[1].markdown("**%s**" % it["party"])
            c[2].write(it["product"])
            c[3].markdown(desc, unsafe_allow_html=True)
            c[4].markdown("**%.2f kg**" % wt)
            c[5].write(driver_badge(it["driverReceived"]))
            if c[6].button("✕", key="rmp_%d_%d" % (i, len(ss.w_pending))):
                ss.w_pending.pop(i)
                st.rerun()
        st.markdown("`%d item%s pending` · **Total: %.2f kg**"
                    % (len(ss.w_pending), "s" if len(ss.w_pending) > 1 else "", total))
        c1, c2 = st.columns(2)
        if c1.button("✕ Clear All", use_container_width=True):
            ss.w_pending = []
            st.rerun()
        if c2.button("💾 Save All to Sheet", type="primary", use_container_width=True):
            rows = []
            for it in ss.w_pending:
                dr = it["driverReceived"]
                if it["product"] == "Barbed Wire":
                    details = "\n".join("Bundle %d: %s kg | Total: %s kg" % (i + 1, b["weightPerBundle"], b["totalWeight"])
                                        for i, b in enumerate(it["bundles"]))
                    rows.append([it["ts"], it["party"], it["product"], it["bwSize"], it["noOfBundles"],
                                 details, it["grandTotal"], "", "", "", "", "", "", "", "", dr])
                else:
                    for i, c in enumerate(it["clItems"]):
                        first = i == 0
                        rows.append([it["ts"] if first else "", it["party"] if first else "",
                                     it["product"] if first else "", "", "", "", "",
                                     i + 1, c["clSize"], c["gauge"], c["heightUnit"], c["heightNum"],
                                     c["length"], c["weight"], c["bundles"], dr if first else ""])
            try:
                with st.spinner("Saving %d rows…" % len(rows)):
                    wd.save_rows(rows)
                ss.w_pending = []
                ss.w_pv += 1
                ss.w_v += 1
                ss.w_flash = ("ok", "Saved %d row(s) to Sheet6!" % len(rows))
                st.rerun()
            except Exception as ex:
                st.error("Failed: %s" % ex)


# ═══ EDIT DIALOG ═══
@st.dialog("✎ Edit Entry", width="large")
def edit_dialog(entry):
    r = list(entry["data"])
    is_bw = r[2] == "Barbed Wire"
    k = "e%d_" % entry["rowIndex"]
    c1, c2 = st.columns(2)
    party_e = c1.text_input("Party Name", fmt(r[1]), key=k + "party")
    c2.text_input("Product", fmt(r[2]), disabled=True, key=k + "prod")
    if is_bw:
        c1, c2 = st.columns(2)
        bw = c1.text_input("BW Size", fmt(r[3]), key=k + "bw")
        nb = c2.text_input("No. of Bundles", fmt(r[4]), key=k + "nb")
        det = st.text_area("Bundle Details", fmt(r[5]), height=110, key=k + "det")
        gt = st.text_input("Grand Total Weight (kg)", fmt(r[6]), key=k + "gt")
    else:
        c = st.columns(3)
        item_no = c[0].text_input("CL Item No", fmt(r[7]), key=k + "no")
        cl_size = c[1].text_input("CL Size", fmt(r[8]), key=k + "cls")
        gauge = c[2].text_input("Gauge", fmt(r[9]), key=k + "g")
        c = st.columns(3)
        hu = c[0].selectbox("Height Unit", wd.HEIGHT_UNITS, key=k + "hu",
                            index=wd.HEIGHT_UNITS.index(r[10]) if r[10] in wd.HEIGHT_UNITS else 0)
        hn = c[1].text_input("Height Number", fmt(r[11]), key=k + "hn")
        ln = c[2].text_input("Length", fmt(r[12]), key=k + "ln")
        c = st.columns(2)
        wt = c[0].text_input("Weight (kg)", fmt(r[13]), key=k + "wt")
        cb = c[1].text_input("No. of Bundles", fmt(r[14]), key=k + "cb")
    cur = fmt(r[15])
    dr = st.radio("🚛 Driver Receiving Received? *", ["Yes", "No"], horizontal=True, key=k + "dr",
                  index=["Yes", "No"].index(cur) if cur in ("Yes", "No") else None)
    if st.button("Save Changes", type="primary"):
        r[1] = party_e.strip()
        if not r[1]:
            st.error("✗ Party name cannot be empty."); return
        if is_bw:
            r[3], r[4], r[5], r[6] = bw.strip(), nb, det, gt
            if not r[3]:
                st.error("✗ BW Size cannot be empty."); return
        else:
            r[7:15] = [item_no, cl_size.strip(), gauge.strip(), hu, hn, ln.strip(), wt, cb]
            if not all(str(x).strip() for x in r[8:14]):
                st.error("✗ Please fill all CL fields."); return
        if not dr:
            st.error("✗ Driver Receiving Received? is mandatory — select Yes or No."); return
        r[15] = dr
        try:
            wd.update_row(entry["rowIndex"], r)
            ss.w_flash = ("ok", "✓ Entry updated successfully!")
            st.rerun()
        except Exception as ex:
            st.error("✗ Failed: %s" % ex)


@st.dialog("Delete entry?")
def delete_dialog(row_index, label):
    st.write("Delete this row from Sheet6?")
    st.code(label)
    c1, c2 = st.columns(2)
    if c1.button("Delete", type="primary"):
        try:
            wd.delete_row(row_index)
            ss.w_flash = ("ok", "Entry deleted.")
            st.rerun()
        except Exception as ex:
            st.error("Delete failed: %s" % ex)
    if c2.button("Cancel"):
        st.rerun()


def describe(r):
    if r[2] == "Barbed Wire":
        return "Size: %s | Bdls: %s" % (fmt(r[3]), fmt(r[4])), "%s kg" % fmt(r[6])
    return ("CL#%s | %s G%s | H:%s%s | L:%s" % (fmt(r[7]), fmt(r[8]), fmt(r[9]), fmt(r[11]), fmt(r[10]), fmt(r[12])),
            "Bdls: %s · Wt: %s kg" % (fmt(r[14]) or "—", fmt(r[13])))


# ═══ TODAY'S ENTRIES ═══
with st.container(border=True):
    c1, c2 = st.columns([4, 1])
    c1.markdown("**TODAY'S ENTRIES**")
    if c2.button("↻ Refresh", use_container_width=True):
        wd.clear_cache()
    try:
        today = wd.today_entries()
        all_rows = wd.all_entries()
    except Exception as ex:
        sheets.reset()
        st.error("Failed to load entries: %s" % ex)
        st.stop()

    if not today:
        st.caption("No entries recorded today yet.")
    else:
        bw_n = sum(1 for e in today if e["data"][2] == "Barbed Wire")
        tot = sum((sheets.to_float(e["data"][6]) if e["data"][2] == "Barbed Wire"
                   else sheets.to_float(e["data"][13])) or 0 for e in today)
        m = st.columns(4)
        m[0].metric("Total Rows", len(today))
        m[1].metric("Barbed Wire", bw_n)
        m[2].metric("Chain Link", len(today) - bw_n)
        m[3].metric("Total Weight", "%.2f kg" % tot)
        table = []
        for i, e in enumerate(today):
            r = e["data"]
            ts = str(r[0])
            d, w = describe(r)
            table.append({"#": i + 1, "Time": ts.split(" ", 1)[1] if " " in ts else ts, "Party": fmt(r[1]),
                          "Product": fmt(r[2]), "Details": d, "Weight / Info": w,
                          "Driver Rcvd?": driver_badge(r[15])})
        st.dataframe(pd.DataFrame(table), hide_index=True, use_container_width=True)
        c1, c2 = st.columns([3, 1])
        pick = c1.selectbox("Edit entry #", range(len(today)), format_func=lambda i: "#%d — %s %s" % (
            i + 1, fmt(today[i]["data"][1]), fmt(today[i]["data"][2])), label_visibility="collapsed")
        if c2.button("✎ Edit", use_container_width=True):
            edit_dialog(today[pick])

# ═══ FULL LOG ═══
with st.expander("Full Entry Log — Sheet6 (%d rows)" % len(all_rows)):
    log = []
    for i, r in enumerate(all_rows):
        d, w = describe(r)
        log.append({"#": i + 1, "Timestamp": fmt(r[0]), "Party": fmt(r[1]), "Product": fmt(r[2]),
                    "Details": d, "Weight / Bundles": w, "Driver Rcvd?": driver_badge(r[15])})
    if log:
        st.dataframe(pd.DataFrame(log), hide_index=True, use_container_width=True)
        c1, c2 = st.columns([3, 1])
        pick = c1.selectbox("Delete row #", range(len(all_rows)), index=None, placeholder="Choose a row to delete",
                            format_func=lambda i: "#%d — %s %s %s" % (i + 1, fmt(all_rows[i][0]),
                                                                      fmt(all_rows[i][1]), fmt(all_rows[i][2])),
                            label_visibility="collapsed")
        if c2.button("🗑 Delete", use_container_width=True, disabled=pick is None):
            delete_dialog(pick, "#%d  %s  %s  %s" % (pick + 1, fmt(all_rows[pick][0]),
                                                      fmt(all_rows[pick][1]), fmt(all_rows[pick][2])))
    else:
        st.caption("No entries yet.")
