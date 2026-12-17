"""Shrink phone photos and store them in Google Drive.

Two ways to store (set one in secrets):
  photo_relay_url  -> small Apps Script (apps_script/PhotoRelay.gs) saves into your own Drive.
                      Works with any Google account. Recommended.
  drive_folder_id  -> the service account uploads straight to a folder in a *Shared Drive*.
                      (Service accounts have no space of their own, so a normal
                       "My Drive" folder will fail with a storage-quota error.)
"""
import base64
import io
import json
import uuid

import requests
import streamlit as st
from PIL import Image, ImageOps


def compress(uploaded_file, max_w=800, quality=70):
    """Same as the old page: max 800 px wide, JPEG quality 70."""
    img = Image.open(uploaded_file)
    img = ImageOps.exif_transpose(img).convert("RGB")
    if img.width > max_w:
        img = img.resize((max_w, round(img.height * max_w / img.width)))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=quality)
    return buf.getvalue()


def _name(timestamp, label):
    stamp = "".join(c if c.isalnum() else "-" for c in str(timestamp))
    return "%s.%s.%s.jpg" % (stamp, label, uuid.uuid4().hex[:6])


def upload(jpeg_bytes, timestamp, label):
    name = _name(timestamp, label)
    relay = st.secrets.get("photo_relay_url", "")
    if relay:
        r = requests.post(relay, timeout=90, data=json.dumps({
            "token": st.secrets.get("photo_relay_token", ""),
            "name": name,
            "data": base64.b64encode(jpeg_bytes).decode(),
        }))
        try:
            res = r.json()
        except ValueError:
            raise RuntimeError("Photo relay did not answer properly (check its URL / access).")
        if not res.get("ok"):
            raise RuntimeError("Photo relay: %s" % res.get("error", "unknown error"))
        return res["url"]

    folder = st.secrets.get("drive_folder_id", "")
    if folder:
        return _drive_upload(jpeg_bytes, name, folder)
    raise RuntimeError("No photo storage set. Add photo_relay_url or drive_folder_id to secrets.")


def _drive_upload(data, name, folder):
    from google.auth.transport.requests import AuthorizedSession
    from google.oauth2.service_account import Credentials

    from sheets import service_account_info
    creds = Credentials.from_service_account_info(
        service_account_info(),
        scopes=["https://www.googleapis.com/auth/drive"])
    s = AuthorizedSession(creds)
    boundary = "b" + uuid.uuid4().hex
    meta = json.dumps({"name": name, "parents": [folder], "mimeType": "image/jpeg"})
    body = (("--%s\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n%s\r\n"
             "--%s\r\nContent-Type: image/jpeg\r\n\r\n") % (boundary, meta, boundary)).encode()
    body += data + ("\r\n--%s--" % boundary).encode()
    r = s.post("https://www.googleapis.com/upload/drive/v3/files"
               "?uploadType=multipart&supportsAllDrives=true&fields=id,webViewLink",
               data=body, headers={"Content-Type": "multipart/related; boundary=" + boundary})
    if r.status_code >= 300:
        raise RuntimeError("Drive upload failed: %s" % r.text[:300])
    f = r.json()
    # "Anyone with the link can view", like the old script. May be blocked by domain policy.
    s.post("https://www.googleapis.com/drive/v3/files/%s/permissions?supportsAllDrives=true" % f["id"],
           json={"role": "reader", "type": "anyone"})
    return f.get("webViewLink") or "https://drive.google.com/file/d/%s/view" % f["id"]
