"""Sign-in for the GI Loading app.

If secrets has an [auth] section -> "Sign in with Google" (st.login), checked against allowed_emails.
Otherwise -> email + password from the [users] section of secrets.
"""
import hmac

import streamlit as st


def _allowed():
    return [e.strip().lower() for e in st.secrets.get("allowed_emails", [])]


def require_login():
    """Returns the signed-in email, or shows a sign-in screen and stops the page."""
    if "auth" in st.secrets:
        if not st.user.is_logged_in:
            st.subheader("Sign in")
            st.button("Sign in with Google", type="primary", on_click=st.login)
            st.stop()
        email = (st.user.get("email") or "").lower()
        if email not in _allowed():
            st.error("Access denied — %s is not authorised." % email)
            st.button("Sign out", on_click=st.logout)
            st.stop()
        with st.sidebar:
            st.caption("Signed in as " + email)
            st.button("Logout", on_click=st.logout)
        return email

    if st.session_state.get("user_email"):
        with st.sidebar:
            st.caption("Signed in as " + st.session_state.user_email)
            if st.button("Logout"):
                del st.session_state["user_email"]
                st.rerun()
        return st.session_state.user_email

    users = {k.strip().lower(): str(v) for k, v in st.secrets.get("users", {}).items()}
    with st.form("login"):
        st.subheader("Sign in")
        email = st.text_input("Email").strip().lower()
        pw = st.text_input("Password", type="password")
        if st.form_submit_button("Sign in", type="primary"):
            if email in users and hmac.compare_digest(users[email], pw):
                st.session_state.user_email = email
                st.rerun()
            st.error("Wrong email or password.")
    st.stop()
