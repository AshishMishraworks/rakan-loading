"""Rakan Steels loading apps — one Streamlit app, two pages.

Streamlit Community Cloud: Main file path = streamlit_app.py
  Shutter Spring Weight Entry:  https://YOUR-APP.streamlit.app/
  GI Loading Entry:             https://YOUR-APP.streamlit.app/wire
"""
import streamlit as st

st.set_page_config(page_title="Rakan Steels — Loading", page_icon="🚚", layout="centered")

pages = [
    st.Page("spring.py", title="Shutter Spring Weight Entry", icon="🔩", default=True),
    st.Page("wire.py", title="GI Loading Entry", icon="🧱", url_path="wire"),
]
st.navigation(pages, position="top").run()
