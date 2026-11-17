# Trekking Management Application (TMA)

A modern, responsive, role-based web application that helps adventure organizations manage **Treks**, **Trek Staff** and **Trekkers (Users)** — including trek approvals, participant registrations, slot availability and booking tracking.

> **Status: fully tested & working.** All role functionalities (Admin / Staff / Trekker), the 3 Celery background jobs, Redis caching and every business rule (overbooking, duplicate booking, Open-only booking, assigned-staff security) were verified end-to-end with an automated 112-check API test suite.

## Fixes applied during review (v1.0.1)
1. **Unauthenticated API calls returned an HTML login redirect (302) instead of JSON.** Custom `unauthn` / `unauthz` handlers were added in `backend/app.py`, so missing/invalid tokens now always return a clean `401/403` JSON that the Vue/Axios client handles correctly.
2. **Axios interceptor logged users out on any 403** (including business-rule denials like "not the assigned staff"). Now only `401` clears the session (`frontend/src/main.js`).
3. **Platform-injected `DATABASE_URL` env vars crashed startup** with a confusing SQLAlchemy error. `backend/config.py` now ignores non-SQLite `DATABASE_URL` values (the app is SQLite-only by requirement).

---

## 🚀 Key Features

### 🔐 1. Authentication & Security
- Unified login for all roles (Admin / Trek Staff / Trekker).
- Self-registration **only for Trekkers** — Admin pre-exists (created programmatically), Staff accounts are created by the Admin.
- Token authentication via **Flask-Security-Too** (`Authentication-Token` header).
- Route guarding on both the Flask backend (role decorators) and the Vue client (router guards).
- Blacklisted / deactivated accounts are blocked at login.

### 🛡️ 2. Admin Dashboard
- Overview stats: Total Treks, Users, Staff and Bookings.
- **Trek Management**: create, update, approve (Pending → Approved) and remove trekking routes.
- **Staff Management**: add trek staff (login account + profile), deactivate / blacklist / reactivate.
- **User Management**: view and search all trekkers, deactivate / blacklist / reactivate.
- **Assign Staff** to treks.
- **All Bookings view**: complete historical trekking data.
- **Statistics tab**: booking breakdown + most popular treks.
- Buttons to manually trigger the **Daily Reminder** and **Monthly Report** Celery jobs (for demos).

### 🧑‍🔧 3. Trek Staff Dashboard
- Shows only the treks **assigned by the Admin**, with registered trekker count per trek.
- **Manage trek**: update available slots and status — `Open` (start / accept bookings), `Closed`, `Completed`.
- Marking a trek **Completed** automatically completes its active bookings.
- **Participants list** for each assigned trek (name, contact, booking date, payment status).
- Only the **assigned staff member** can manage a trek (enforced server-side).

### 🥾 4. Trekker (User) Dashboard
- Self register, login, edit profile (name, phone).
- **Browse treks** (Approved + Open) with **search & filters**: difficulty, location, duration.
- **Book treks** — enforced business rules:
  - booking allowed **only when trek status is Open**,
  - **no overbooking** beyond available slots,
  - **no duplicate bookings** for the same trek,
  - slots are decremented on booking and restored on cancellation.
- **My Bookings**: booking status, trek status, complete trekking history, cancel booking, basic payment simulation (`Pay` marks the booking as Paid).
- **Export booking history as CSV** — a Celery async job that generates the CSV and alerts the user via in-app notification + email.

### ⚙️ 5. Background Jobs (Celery + Redis)
| Job | Type | Schedule | What it does |
| --- | --- | --- | --- |
| Daily Reminders | Scheduled | every day at **9:00 AM** | Emails users with active bookings on treks starting within the next 3 days (start date + instructions). |
| Monthly Activity Report | Scheduled | **1st of every month, 6:00 AM** | HTML report for the Admin: treks conducted, users participated, popular treks. Saved to `backend/static/reports/` and emailed. |
| Export Booking History | User-triggered (async) | from trekker dashboard | Generates CSV (`User ID, Trek Name, Location, Booking Status, Dates`), saves to `backend/static/exports/`, notifies the user. |

### ⚡ 6. Performance & Caching
- The frequently accessed treks list (used by trekker search) is cached in **Redis** with a **5-minute expiry (TTL)**.
- The cache is also cleared whenever treks or bookings change, so users never see stale data.
- Redis is used both as **cache** and as **Celery broker + result backend** (separate DBs 0/1/2).

---

## 🛠️ Architecture & Tech Stack

### Backend
- **Flask**: application framework.
- **Flask-RESTful**: REST API implementation (all endpoints under `/api/v1`).
- **Flask-Security-Too**: password hashing (bcrypt) + token based authentication & role checks.
- **Flask-SQLAlchemy**: relational DB object mapper.
- **SQLite**: programmatically managed local database (created via model code on first run).
- **Redis**: caching + Celery broker.
- **Celery**: background job queue (worker + beat scheduler).

### Frontend
- **Vue 3 + Vite**: component based UI (`.vue` single-file components).
- **Vue Router**: client-side routes & role guards.
- **Pinia**: reactive state stores (auth, toast notifications).
- **Bootstrap 5**: responsive styling (single UI for mobile + desktop).
- **FontAwesome**: icons.
- **Axios**: HTTP client with automatic auth-token header.

### Project Structure
```
Trekking-Management-Application/
├── backend/
│   ├── app.py                 # Flask app, API wiring, programmatic admin creation
│   ├── config.py              # All configuration (DB, Redis, Celery, Mail)
│   ├── database.py            # SQLAlchemy instance
│   ├── models.py              # User, Role, StaffProfile, Trek, Booking, Notification
│   ├── user_datastore.py      # Flask-Security datastore
│   ├── mail.py                # Email sender (falls back to sent_emails.log locally)
│   ├── celery_app.py          # Celery config + 3 background tasks + beat schedule
│   ├── requirements.txt
│   └── controllers/
│       ├── auth_apis.py       # Login / Register (trekker) / Logout
│       ├── admin_apis.py      # Stats, treks CRUD, staff & user management, bookings, task triggers
│       ├── staff_apis.py      # Staff dashboard, trek manage, participants
│       ├── user_apis.py       # Profile, treks (cached), bookings, export
│       └── notification_apis.py
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── main.js            # Axios interceptors (auth token)
        ├── App.vue
        ├── router/index.js    # Routes + role guards
        ├── stores/            # Pinia stores (auth, notifications)
        ├── components/        # CustomNavbar, StatsCard, Toast
        └── views/             # Login, Register, AdminDashboard, StaffDashboard, UserDashboard
```

---

## 📥 How to Run (Local Setup — 5 terminals)

### Prerequisites
1. **Python 3.10+** — `python --version`
2. **Node.js 18+ & NPM** — `node -v`
3. **Redis Server** running locally on port `6379` (must be installed & running *before* anything else)
   - Windows: use [Memurai](https://www.memurai.com/) (runs as a service) or Redis inside WSL: `sudo apt install redis-server && sudo service redis-server start`
   - Linux: `sudo apt install redis-server` then `sudo service redis-server start`
   - macOS: `brew install redis` then `brew services start redis`
   - Verify it works: `redis-cli ping` → must answer `PONG`

### Terminal 1 — Backend (Flask API + auto-created DB + auto-created Admin)
```powershell
cd Trekking-Management-Application
python -m venv .venv
.venv\Scripts\Activate.ps1          # Windows
# source .venv/bin/activate         # Linux / macOS
pip install -r backend/requirements.txt

cd backend
python app.py
```
- API starts on: `http://localhost:5000`
- The SQLite database (`backend/instance/trekking_management.db`) and the **single Admin account are created automatically** on first run — no manual DB setup.
- Pre-created Admin credentials: **`admin@trekapp.com` / `admin123`**

### Terminal 2 — Celery Worker (executes background tasks)
```powershell
cd Trekking-Management-Application
.venv\Scripts\Activate.ps1
cd backend
celery -A celery_app.celery worker --loglevel=info --pool=solo
```

### Terminal 3 — Celery Beat (scheduler for the 2 scheduled jobs)
```powershell
cd Trekking-Management-Application
.venv\Scripts\Activate.ps1
cd backend
celery -A celery_app.celery beat --loglevel=info
```

### Terminal 4 — Frontend (Vue 3 + Vite dev server)
```powershell
cd Trekking-Management-Application\frontend
npm install        # first time only
npm run dev
```
- Open **http://localhost:3000** in your browser.
- The Vite dev server proxies `/api` and `/static` requests to the Flask backend on port 5000 — nothing else to configure.

### (Optional) Terminal 5 — Local SMTP debug server to *see* the emails live
```powershell
python -m smtpd -n -c DebuggingServer localhost:8025
```
Without it, every email is still written to `backend/sent_emails.log`, so the demo works either way.

> Tips
> - Start order: Redis → Flask → Celery worker → Celery beat → Vite.
> - `--pool=solo` is required on Windows (Celery's default prefork pool is broken there).
> - For demo purposes you do **not** need to wait for the 9 AM / 1st-of-month schedules: the Admin dashboard has **"Run Daily Reminders"** and **"Run Monthly Report"** buttons that trigger the same Celery tasks on demand. The CSV export button is on the trekker dashboard.

---

## 🧭 Suggested Demo Flow

1. **Login as Admin** (`admin@trekapp.com` / `admin123`) → Treks tab → **Create Trek** (status: Pending) → **Approve** it → Staff tab → **Add Trek Staff** → Treks tab → **Assign staff** to the trek.
2. **Login as Staff** → see assigned trek → **Manage** → set status **Open** (and adjust slots).
3. **Register a Trekker** → Browse treks (use difficulty/location/duration filters) → **Book Now** → My Bookings → **Pay** / **Cancel** → **Export My History (CSV)** → check the notification bell for the download link.
4. Back in **Admin** → Bookings tab (all history), Statistics tab, **Run Daily Reminders** / **Run Monthly Report** (then check the notification bell + `backend/sent_emails.log`).

## 📝 Notes
- Without an SMTP server running, every email is written to `backend/sent_emails.log` (content is fully visible there).
- The SQLite DB lives at `backend/instance/trekking_management.db`. Delete it to reset the app (it will be recreated programmatically on next start).
- CSV exports are served from `/static/exports/`, monthly reports from `/static/reports/`.
