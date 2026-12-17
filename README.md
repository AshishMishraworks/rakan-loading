# Rakan Steels Loading Apps — GitHub + Streamlit

One free Streamlit app with two pages (switch at the top):

- **Shutter Spring Weight Entry** — `https://YOUR-APP.streamlit.app/` (anyone with the link)
- **GI Loading Entry** — `https://YOUR-APP.streamlit.app/wire` (sign-in required)

Data stays in your existing **Google Sheets** (Sheet1; Sheet6 + Settings), so old entries show up.
Spring photos go to the same Google Drive folder as before.

---

## Step 1 — Google service account (lets the app read/write the sheets)

1. <https://console.cloud.google.com/> → create a project.
2. **APIs & Services → Library** → enable **Google Sheets API** and **Google Drive API**.
3. **Credentials → Create credentials → Service account** → Done.
   Open it → **Keys → Add key → JSON**. Keep the downloaded file private.
4. Open **both** Google Sheets → **Share** → paste the service account email
   (`…@….iam.gserviceaccount.com`) → **Editor**.

## Step 2 — Photo relay (keeps photos in your Drive)

Service accounts have no Drive space of their own, so photos are saved through a tiny Apps Script that runs as you:

1. <https://script.google.com> → **New project** → paste `apps_script/PhotoRelay.gs`.
2. Change `TOKEN` to a long random text.
3. **Deploy → New deployment → Web app** · Execute as **Me** · Who has access **Anyone** → Deploy → allow access.
4. Copy the **Web app URL**.

(If your Workspace has Shared Drives you can skip this and use `drive_folder_id` instead — see the secrets example.)

## Step 3 — Put the code on GitHub

1. <https://github.com/new> → name it e.g. `rakan-loading` → **Private** → Create.
2. **Add file → Upload files** → drag in everything from this folder
   (`streamlit_app.py`, `requirements.txt`, `lib/`, `app_pages/`, `apps_script/`, `.streamlit/` (config + secrets example), `.gitignore`, `README.md`)
   → **Commit changes**.
   **Never upload the JSON key or a real `secrets.toml`.**

## Step 4 — Deploy on Streamlit Community Cloud

1. <https://share.streamlit.io> → sign in with GitHub → **Create app → Deploy a public app from GitHub**.
2. Repository: `rakan-loading`, Branch: `main`, Main file: `streamlit_app.py`.
   Optionally choose a nice URL, e.g. `rakan-loading`.
3. **Advanced settings → Secrets** → paste the contents of `.streamlit/secrets.toml.example`
   and fill in:
   - `wire_sheet_id`
   - `photo_relay_url` and `photo_relay_token`
   - `[users]` — one line per person (`"email" = "password"`), replacing the old ALLOWED_EMAILS list
   - `[gcp_service_account]` — copy each value from the JSON key
     (keep the `\n` inside `private_key` exactly as in the JSON)
4. **Deploy**. First start takes 2–3 minutes.

To change users or settings later: app → **⋮ → Settings → Secrets** → edit → Save (the app restarts).
To change code: edit the file on GitHub → the app updates by itself in about a minute.

---

## Good to know

- **Sleeping:** free Streamlit apps go to sleep after a few days with no visitors. The first person then clicks
  *"Yes, get this app back up"* and waits ~30 seconds.
- **Sign-in with passwords** lasts while the browser tab is open; a full page reload asks again.
  For a remembered login, use the optional **Sign in with Google** section in the secrets example
  (needs an OAuth client in Google Cloud with redirect URL `https://YOUR-APP.streamlit.app/oauth2callback`).
- **Camera:** on phones, *Upload* offers the camera.
- "Today" uses India time. Timestamps are saved as plain text so Sheets can't turn them into dates.
- Reads are cached for 60 seconds; the **Refresh** buttons reload straight away.

## Run on your own PC (optional)

```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # then fill it in
streamlit run streamlit_app.py
```
