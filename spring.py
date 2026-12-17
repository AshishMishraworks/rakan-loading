"""Shutter Spring Weight Entry — Streamlit version of index2.html."""
import streamlit as st

import auth, photos, sheets
import spring_data as sd

ss = st.session_state
ENTRY, TODAY = "✏️ Entry Form", "📋 Today's Entries"
PHOTO_KINDS = [("bilti", "📄 Bilti Photo *", "Bilti"),
               ("manual", "🏗 Manual Loading Photo *", "Manual"),
               ("vehicle", "🚛 Vehicle No. Photo *", "Vehicle")]

st.markdown("""
<div style="background:#1e3a5f;border-bottom:4px solid #f59e0b;padding:14px 20px;border-radius:8px;margin-bottom:12px">
  <div style="font-size:21px;font-weight:700;letter-spacing:.1em;color:#fff">SHUTTER SPRING WEIGHT ENTRY</div>
  <div style="font-size:11px;color:#fbbf24;letter-spacing:.22em">LOADING SLIP — WEIGHT RECORDING FORM</div>
</div>""", unsafe_allow_html=True)

if st.secrets.get("spring_require_login", False):
    auth.require_login()

ss.setdefault("sp_queue", [])    # sizes waiting for "Submit All"
ss.setdefault("sp_all", 0)       # bump -> whole form resets
ss.setdefault("sp_v", 0)         # bump -> size / boriya / weights reset
ss.setdefault("sp_view", ENTRY)
ss.setdefault("sp_banner", "")

if ss.get("sp_flash"):
    kind, msg = ss.pop("sp_flash")
    (st.success if kind == "ok" else st.error)(msg)


def total_box(total, label="⚖ TOTAL WEIGHT"):
    st.markdown(
        '<div style="background:#d1fae5;border:2px solid #059669;border-radius:8px;padding:12px 18px;'
        'display:flex;justify-content:space-between;align-items:center;margin:6px 0 4px">'
        '<b style="color:#065f46;letter-spacing:.15em">%s</b>'
        '<span style="font-family:monospace;font-size:26px;font-weight:700;color:#065f46">%.2f kg</span>'
        '</div>' % (label, total), unsafe_allow_html=True)


def weight_inputs(count, prefix, existing=None):
    """Two weight boxes per row (stays in order on phones too)."""
    weights = []
    for start in range(0, count, 2):
        cols = st.columns(2)
        for j in range(2):
            i = start + j
            if i >= count:
                break
            val = None
            if existing and i < len(existing):
                val = sheets.to_float(existing[i])
            weights.append(cols[j].number_input(
                "Spring #%d" % (i + 1), min_value=0.0, step=0.01, format="%.2f",
                value=val, key="%s_w%d" % (prefix, i)))
    return weights


# ── callbacks (they run before the page is drawn, so they may change widgets) ──
def go_add_sizes(entry):
    ss.sp_all += 1
    ss["sp_vendor_%d" % ss.sp_all] = entry["vendorName"]
    ss["sp_loading_%d" % ss.sp_all] = entry["loadingNo"]
    ss.sp_queue = []
    ss.sp_banner = entry["vendorName"]
    ss.sp_view = ENTRY
    ss.sp_flash = ("ok", "✓ Vendor pre-filled. Enter new size details.")


def clear_banner():
    ss.sp_all += 1
    ss.sp_banner = ""


# ── EDIT DIALOG ─────────────────────────────────────────────────────
@st.dialog("✏️ Edit Entry", width="large")
def edit_dialog(e):
    p = "ed_%d" % e["rowIndex"]
    c1, c2 = st.columns(2)
    vendor = c1.text_input("Vendor Name *", e["vendorName"], key=p + "_vendor")
    loading = c2.text_input("Loading No.", e["loadingNo"], key=p + "_loading")
    c1, c2 = st.columns(2)
    size = c1.selectbox("Size *", sd.SIZES, key=p + "_size",
                        index=sd.SIZES.index(e["size"]) if e["size"] in sd.SIZES else None)
    boriya = c2.number_input("Total Boriya of Spring *", 0, 50, min(e["boriya"], 50), key=p + "_boriya")
    weights = []
    if boriya:
        st.caption("INDIVIDUAL SPRING WEIGHTS (KG)")
        weights = weight_inputs(boriya, p, e["weights"])
        total = sum(w or 0 for w in weights)
        total_box(total)
    st.caption("PHOTO DOCUMENTATION — upload only to replace")
    cols = st.columns(3)
    new_files = {}
    for col, (k, label, _) in zip(cols, PHOTO_KINDS):
        with col:
            if e[k + "Url"]:
                st.link_button("🔗 View existing", e[k + "Url"])
            new_files[k] = st.file_uploader(label, type=["jpg", "jpeg", "png", "webp"], key=p + "_ph_" + k)
    if st.button("💾 Save Changes", type="primary"):
        if not vendor.strip():
            st.error("Please enter Vendor Name."); return
        if not size:
            st.error("Please select a Size."); return
        if boriya <= 0:
            st.error("Total Boriya must be at least 1."); return
        missing = [lbl.replace(" *", "") for k, lbl, _ in PHOTO_KINDS if not (new_files[k] or e[k + "Url"])]
        if missing:
            st.error("Please upload: " + ", ".join(missing) + "."); return
        try:
            with st.spinner("Saving…"):
                urls = []
                for k, _, label in PHOTO_KINDS:
                    f = new_files[k]
                    urls.append(photos.upload(photos.compress(f), e["timestamp"], label) if f else e[k + "Url"])
                sd.update_entry(e["rowIndex"], {
                    "timestamp": e["timestamp"], "vendorName": vendor.strip(),
                    "loadingNo": loading.strip(), "size": size, "boriya": boriya,
                    "weights": weights, "totalWeight": sum(w or 0 for w in weights)}, urls)
            ss.sp_flash = ("ok", "✓ Entry updated!")
            st.rerun()
        except Exception as ex:
            st.error("✗ Error: %s" % ex)


# ── VIEW SWITCH ─────────────────────────────────────────────────────
view = st.radio("View", [ENTRY, TODAY], key="sp_view", horizontal=True, label_visibility="collapsed")

if view == ENTRY:
    a, v = ss.sp_all, ss.sp_v
    if ss.sp_banner:
        c1, c2 = st.columns([5, 1])
        c1.info("➕ Adding new size for vendor: **%s**" % ss.sp_banner)
        c2.button("✕ Clear", on_click=clear_banner)

    with st.container(border=True):
        st.markdown("**LOADING DETAILS**")
        c1, c2 = st.columns(2)
        vendor = c1.text_input("Vendor Name *", key="sp_vendor_%d" % a, placeholder="Enter vendor name")
        loading = c2.text_input("Loading No.", key="sp_loading_%d" % a, placeholder="e.g. 1, UP78FT4083")
        c1, c2 = st.columns(2)
        size = c1.selectbox("Size *", sd.SIZES, index=None, placeholder="— Select Size —",
                            key="sp_size_%d_%d" % (a, v))
        boriya = c2.number_input("Total Boriya of Spring *", 0, 50, 0, key="sp_boriya_%d_%d" % (a, v))

    weights, total = [], 0.0
    if boriya:
        with st.container(border=True):
            st.markdown("**INDIVIDUAL SPRING WEIGHTS (KG)**")
            weights = weight_inputs(boriya, "sp_%d_%d" % (a, v))
            total = sum(w or 0 for w in weights)
            total_box(total)

    with st.container(border=True):
        st.markdown("**PHOTO DOCUMENTATION** (all 3 required — on a phone, tap *Upload* to use the camera)")
        files = {}
        for col, (k, label, _) in zip(st.columns(3), PHOTO_KINDS):
            with col:
                files[k] = st.file_uploader(label, type=["jpg", "jpeg", "png", "webp"], key="sp_ph_%s_%d" % (k, a))
                if files[k]:
                    st.image(files[k], use_container_width=True)

    if ss.sp_queue:
        with st.container(border=True):
            st.markdown("**SIZES QUEUED FOR SUBMISSION** — saved when you click *Submit All*  "
                        "· `%d SIZE%s QUEUED`" % (len(ss.sp_queue), "" if len(ss.sp_queue) == 1 else "S"))
            for i, q in enumerate(list(ss.sp_queue)):
                c1, c2 = st.columns([5, 1])
                c1.markdown("**%d.** Size **%s** · Boriya **%d** · Loading No **%s** · ⚖ **%.2f kg**"
                            % (i + 1, q["size"], q["boriya"], q["loadingNo"] or "—", q["totalWeight"]))
                if c2.button("✕ Remove", key="rmq_%d_%d" % (i, len(ss.sp_queue))):
                    ss.sp_queue.pop(i)
                    ss.sp_flash = ("ok", "Size removed from queue.")
                    st.rerun()
            total_box(sum(q["totalWeight"] for q in ss.sp_queue), "⚖ GRAND TOTAL (ALL SIZES)")

    def capture():
        if not vendor.strip():
            st.error("Please enter Vendor Name."); return None
        if not size:
            st.error("Please select a Size."); return None
        if boriya <= 0:
            st.error("Total Boriya must be at least 1."); return None
        return {"timestamp": sd.timestamp(), "vendorName": vendor.strip(),
                "loadingNo": loading.strip(), "size": size, "boriya": boriya,
                "weights": weights, "totalWeight": round(total, 2)}

    n = len(ss.sp_queue)
    c1, c2 = st.columns(2)
    if c1.button("➕ Add More Sizes", use_container_width=True):
        entry = capture()
        if entry:
            ss.sp_queue.append(entry)
            ss.sp_v += 1
            ss.sp_flash = ("ok", "✓ Size %s queued! Fill in the next size." % entry["size"])
            st.rerun()
    if c2.button("Submit All (%d)" % (n + 1) if n else "Submit Entry", type="primary",
                 use_container_width=True):
        # With sizes queued and nothing new filled in, just save the queue.
        entry, ok = None, True
        if not (n and not size and not boriya):
            entry = capture()
            ok = entry is not None
        entries = ss.sp_queue + ([entry] if entry else [])
        missing = [lbl.replace(" *", "") for k, lbl, _ in PHOTO_KINDS if not files[k]]
        if ok and missing:
            st.error("Please upload: " + ", ".join(missing) + ".")
            ok = False
        if ok:
            try:
                with st.spinner("Saving…"):
                    ts = entries[0]["timestamp"]
                    urls = [photos.upload(photos.compress(files[k]), ts, label) for k, _, label in PHOTO_KINDS]
                    sd.save_entries(entries, urls)
                ss.sp_queue = []
                ss.sp_all += 1
                ss.sp_banner = ""
                m = len(entries)
                ss.sp_flash = ("ok", "✓ Entry saved successfully!" if m == 1 else
                               "✓ %d size entries saved successfully!" % m)
                st.rerun()
            except Exception as ex:
                st.error("✗ Error: %s" % ex)

else:  # ── TODAY'S ENTRIES ──
    d = sheets.now()
    c1, c2 = st.columns([4, 1])
    c1.markdown("`Date: %d/%d/%d`" % (d.day, d.month, d.year))
    if c2.button("🔄 Refresh"):
        sd.clear_cache()
    try:
        entries = sd.today_entries()
    except Exception as ex:
        sheets.reset()
        st.error("Failed to load entries: %s" % ex)
        entries = None
    if entries is not None and not entries:
        st.info("📭 No entries found for today")
    groups = {}
    for idx, e in enumerate(entries or []):
        groups.setdefault(e["vendorName"] or "—", []).append((idx, e))
    for vendor, items in groups.items():
        st.markdown(
            '<div style="background:linear-gradient(135deg,#1e3a5f,#2d5282);border-bottom:3px solid #f59e0b;'
            'border-radius:10px 10px 0 0;padding:9px 16px;color:#fbbf24;font-weight:700;letter-spacing:.1em;'
            'margin-top:10px">🏭 %s <span style="float:right;background:#f59e0b;color:#1e3a5f;'
            'border-radius:12px;padding:1px 10px;font-size:12px">%d ENTR%s</span></div>'
            % (vendor.upper().replace("<", "&lt;"), len(items), "Y" if len(items) == 1 else "IES"),
            unsafe_allow_html=True)
        for idx, e in items:
            with st.container(border=True):
                st.caption("%s · Entry #%d" % (e["timestamp"], idx + 1))
                c = st.columns(4)
                c[0].metric("Loading No.", e["loadingNo"] or "—")
                c[1].metric("Size", e["size"] or "—")
                c[2].metric("Boriya", e["boriya"])
                c[3].metric("Total Weight", "%.2f kg" % e["totalWeight"])
                b = st.columns(5)
                for col, (k, lbl) in zip(b, [("biltiUrl", "📄 Bilti"), ("manualUrl", "🏗 Manual"),
                                             ("vehicleUrl", "🚛 Vehicle")]):
                    if e[k]:
                        col.link_button(lbl, e[k])
                if b[3].button("✏️ Edit", key="edit_%d" % e["rowIndex"]):
                    edit_dialog(e)
                b[4].button("➕ Add Sizes", key="add_%d" % e["rowIndex"], on_click=go_add_sizes, args=(e,))
