# EcoCycle — Python + SQLite

This project keeps the supplied EcoCycle HTML/CSS interface and existing frontend workflows. The browser now talks to a local Python API, and the API stores application records in SQLite (`ecocycle.sqlite3`).

## Requirements

- Python 3.9 or newer
- A modern browser (Chrome or Edge recommended)
- Internet connection only for externally hosted fonts, QR libraries, and optional Gemini AI image analysis

No Python packages need to be installed. The backend uses Python's standard library.

## Run on Windows

1. Extract the `EcoCycle_Python_SQLite.zip` folder.
2. Open the folder in VS Code.
3. Open **Terminal → New Terminal**.
4. Run:

   ```powershell
   python app.py
   ```

   If `python` is not recognised, try `py app.py`.

5. Open **http://127.0.0.1:8000** in Chrome or Edge.
6. Keep the terminal running while using the website. Press `Ctrl+C` in the terminal to stop it.

## Demo logins

| Portal | Email | Password |
|---|---|---|
| Household | `user@eco.demo` | `demo123` |
| Recycling Partner | `partner@eco.demo` | `demo123` |
| Organization | `org@eco.demo` | `demo123` |

The first launch seeds these demo accounts into the SQLite database. New registrations and application activity are saved in the same database.

## Database

- File: `ecocycle.sqlite3` (created automatically beside `app.py`)
- Tables: `records` (collection name, record ID, JSON data, last update)
- Data persists after closing the browser or restarting the Python server.
- Open the database with DB Browser for SQLite if you want to inspect records.

To reset the prototype database, stop the server and delete `ecocycle.sqlite3` plus its `ecocycle.sqlite3-wal` / `ecocycle.sqlite3-shm` files if present. Restart `python app.py`; demo data will be seeded again.

## Important prototype notes

- This is a local development prototype, not a production-secure public deployment. Do not expose the server directly to the internet or use real personal data or passwords.
- The existing frontend's Gemini image analysis is optional. If no Gemini key is configured, its existing on-device/fallback detection path remains available. Never publish a private API key in frontend code.
- QR scanning uses the existing browser camera support; grant camera permission when prompted. Camera access generally requires localhost or HTTPS.
- The app uses the existing role-based screens and workflow. This backend supplies persistence; it does not redesign the UI.
