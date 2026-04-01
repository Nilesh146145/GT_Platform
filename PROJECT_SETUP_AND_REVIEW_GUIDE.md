# Glimmora Project Setup And Review Guide

This guide is written for a beginner.

If someone receives this project as a ZIP folder, they should be able to:

1. extract the folder
2. open it in VS Code
3. install everything correctly
4. run frontend and backend locally
5. understand what has been developed so far
6. review the current auth system without confusion

This project currently has:

- a `Next.js` frontend in the project root
- a `FastAPI` backend inside the [`backend`](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/backend) folder
- PostgreSQL for backend data
- live auth features including:
  - contributor registration
  - enterprise registration
  - email OTP
  - SMS OTP
  - MFA setup with QR code
  - password login
  - Google login
  - Microsoft login
  - forgot password
  - route protection
  - logout and session revocation

## 1. Tools To Install First

Install these tools before opening the project.

### 1.1 VS Code

Install Visual Studio Code:

[https://code.visualstudio.com/](https://code.visualstudio.com/)

### 1.2 Git

Install Git:

[https://git-scm.com/downloads](https://git-scm.com/downloads)

You only need Git if you want to clone the repo or inspect version history.

### 1.3 Python

Install Python `3.11` or newer.

Recommended:

[https://www.python.org/downloads/](https://www.python.org/downloads/)

Important during install:

- check `Add Python to PATH`

After installation, open PowerShell and run:

```powershell
python --version
```

### 1.4 Node.js

Install Node.js `22 LTS`.

Recommended:

[https://nodejs.org/en/download](https://nodejs.org/en/download)

After installation, open PowerShell and run:

```powershell
node -v
npm -v
```

If Node is not `v22.x`, install `nvm-windows` and switch to Node 22:

[https://github.com/coreybutler/nvm-windows/releases](https://github.com/coreybutler/nvm-windows/releases)

Then run:

```powershell
nvm install 22.14.0
nvm use 22.14.0
node -v
```

### 1.5 PostgreSQL

Install PostgreSQL:

[https://www.postgresql.org/download/windows/](https://www.postgresql.org/download/windows/)

During installation, remember:

- the username, usually `postgres`
- the password you set
- the port, usually `5432`

After installation, you can use either:

- `pgAdmin`
- or `psql`

### 1.6 Visual Studio Build Tools For Windows

This project uses `better-sqlite3` in frontend dependencies, so on Windows you should also install C++ build tools.

Install Visual Studio Build Tools:

[https://visualstudio.microsoft.com/downloads/](https://visualstudio.microsoft.com/downloads/)

Then open `Visual Studio Installer`, click `Modify`, and install:

- `Desktop development with C++`

Without this, `npm install` may fail on Windows.

## 2. Extract And Open The Project

1. Extract the ZIP folder.
2. Open VS Code.
3. Click `File -> Open Folder`.
4. Select the extracted project folder:

[`Glimmora-Team-main`](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main)

## 3. Project Structure

Main folders:

- frontend app root: [`Glimmora-Team-main`](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main)
- backend API: [`backend`](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/backend)
- frontend source: [`src`](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/src)
- backend source: [`backend/app`](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/backend/app)

## 4. Create The Database

Create a PostgreSQL database called `glimmora_auth`.

### Option A: Using pgAdmin

1. Open `pgAdmin`
2. Connect to your local PostgreSQL server
3. Right click `Databases`
4. Click `Create -> Database`
5. Enter:

```text
glimmora_auth
```

6. Save

### Option B: Using psql

Run:

```sql
CREATE DATABASE glimmora_auth;
```

### Enable `citext`

Open the `glimmora_auth` database and run:

```sql
CREATE EXTENSION IF NOT EXISTS citext;
```

## 5. Backend Setup

All backend work happens inside the [`backend`](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/backend) folder.

### 5.1 Open a Terminal

In VS Code:

1. click `Terminal`
2. click `New Terminal`

### 5.2 Go To Backend Folder

Run:

```powershell
cd "C:\Users\N7666\OneDrive - Glimmora International\Glimmora-Team-main\backend"
```

### 5.3 Create a Python Virtual Environment

Run:

```powershell
python -m venv .venv
```

### 5.4 Activate the Virtual Environment

Run:

```powershell
.\.venv\Scripts\Activate.ps1
```

If activation is successful, you will see `(.venv)` at the start of the terminal line.

### 5.5 Install Backend Dependencies

Run:

```powershell
python -m pip install -e .
```

## 6. Backend Environment File

### 6.1 Create `.env`

Inside the [`backend`](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/backend) folder:

1. copy [.env.example](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/backend/.env.example)
2. rename the copy to `.env`

### 6.2 Minimum Required Values

Update at least these values:

```env
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/glimmora_auth
JWT_ISSUER=glimmora-auth
JWT_AUDIENCE=glimmora-web
JWT_SECRET_KEY=your-long-random-secret
FERNET_SECRET_KEY=your-fernet-key
FRONTEND_URL=http://localhost:3000
```

### 6.3 Generate `FERNET_SECRET_KEY`

Run:

```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Copy the output into:

```env
FERNET_SECRET_KEY=PASTE_THE_VALUE_HERE
```

## 7. Optional Third-Party Integrations

These are needed only if the reviewer wants to test the full live flows.

### 7.1 Google OAuth

Needed for:

- Continue with Google

Steps:

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create or select a project
3. Open `APIs & Services -> Credentials`
4. Create `OAuth Client ID`
5. Choose `Web application`
6. Add redirect URIs:

```text
http://localhost:8000/api/v1/auth/oauth/google/callback
http://127.0.0.1:8000/api/v1/auth/oauth/google/callback
```

7. Put values in [`backend/.env`](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/backend/.env):

```env
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
GOOGLE_REDIRECT_URI=http://localhost:8000/api/v1/auth/oauth/google/callback
```

### 7.2 Microsoft OAuth

Needed for:

- Continue with Microsoft

Steps:

1. Go to [Microsoft Entra Admin Center](https://entra.microsoft.com/)
2. Open `App registrations`
3. Create `New registration`
4. Supported account types:

```text
Accounts in any organizational directory and personal Microsoft accounts
```

5. Add redirect URI:

```text
http://localhost:8000/api/v1/auth/oauth/microsoft/callback
```

6. Create a client secret under `Certificates & secrets`
7. Put values in [`backend/.env`](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/backend/.env):

```env
MICROSOFT_CLIENT_ID=your_client_id
MICROSOFT_CLIENT_SECRET=your_client_secret
MICROSOFT_TENANT_ID=common
MICROSOFT_REDIRECT_URI=http://localhost:8000/api/v1/auth/oauth/microsoft/callback
```

Important:

- if Microsoft login shows tenant/service principal errors, review `Enterprise applications` in Entra and remove stale entries for the app before retrying

### 7.3 Twilio Verify

Needed for:

- live SMS OTP

Steps:

1. Create a Twilio account: [https://www.twilio.com/try-twilio](https://www.twilio.com/try-twilio)
2. Create a `Verify Service`
3. Enable `SMS` channel
4. Copy values into [`backend/.env`](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/backend/.env):

```env
TWILIO_ACCOUNT_SID=your_account_sid
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_VERIFY_SERVICE_SID=your_verify_service_sid
```

### 7.4 SMTP For Email OTP

Needed for:

- email OTP
- forgot password email OTP

Fastest option is Gmail.

Steps:

1. Turn on 2-Step Verification in Gmail
2. Create a Gmail App Password
3. Put values in [`backend/.env`](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/backend/.env):

```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_16_character_app_password
SMTP_FROM_EMAIL=your_email@gmail.com
SMTP_USE_TLS=true
```

## 8. Create Backend Database Tables

Inside the backend terminal, run:

```powershell
python -m app.db.init_db
```

This creates the current auth tables in PostgreSQL.

## 9. Start The Backend

Inside the [`backend`](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/backend) folder, with `(.venv)` active, run:

```powershell
uvicorn app.main:app
```

Backend will run at:

[http://localhost:8000](http://localhost:8000)

Health check URLs:

- [http://localhost:8000/health](http://localhost:8000/health)
- [http://localhost:8000/api/v1/auth/health](http://localhost:8000/api/v1/auth/health)
- Swagger docs: [http://localhost:8000/docs](http://localhost:8000/docs)

Keep this terminal open.

## 10. Frontend Setup

Frontend work happens in the project root:

[`Glimmora-Team-main`](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main)

### 10.1 Open a New Terminal

Open a second terminal in VS Code.

### 10.2 Go To Project Root

Run:

```powershell
cd "C:\Users\N7666\OneDrive - Glimmora International\Glimmora-Team-main"
```

### 10.3 Install Frontend Dependencies

Run:

```powershell
npm install
```

### 10.4 Create Frontend Environment File

Create a file called `.env.local` in the project root.

You can copy from [.env.local.example](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/.env.local.example)

Content:

```env
NEXT_PUBLIC_AUTH_API_URL=http://localhost:8000/api/v1
```

If `.env.local` is missing, the frontend still defaults to `http://localhost:8000/api/v1`, but keeping the file is clearer for reviewers.

### 10.5 Start The Frontend

Run:

```powershell
npm run dev
```

Frontend will run at:

[http://localhost:3000](http://localhost:3000)

Keep this terminal open too.

## 11. What To Run Together

To review the project properly, both must be running:

### Terminal 1

Backend:

```powershell
cd "C:\Users\N7666\OneDrive - Glimmora International\Glimmora-Team-main\backend"
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app
```

### Terminal 2

Frontend:

```powershell
cd "C:\Users\N7666\OneDrive - Glimmora International\Glimmora-Team-main"
npm run dev
```

## 12. Developed Auth Features To Review

The following flows are already implemented and can be reviewed.

### 12.1 Manual Contributor Registration

Flow:

1. Open [http://localhost:3000](http://localhost:3000)
2. Click `Get Started`
3. Select `Contributor`
4. Choose `Register manually`
5. Complete registration
6. Verify required OTPs
7. User is redirected to MFA setup
8. Scan QR code in Microsoft Authenticator or Google Authenticator
9. Verify first TOTP
10. Save recovery codes
11. User reaches contributor dashboard

### 12.2 Manual Enterprise Registration

Same flow as above, but choose `Enterprise`.

After MFA setup, the enterprise user goes into the enterprise flow/dashboard.

### 12.3 Password Login

Flow:

1. Open [http://localhost:3000/auth/login](http://localhost:3000/auth/login)
2. Enter email and password
3. If MFA is not set up, user goes to MFA setup
4. If MFA is already set up, user goes to MFA verify step
5. After valid TOTP, user reaches the correct dashboard

### 12.4 Google Login

Flow:

1. Open login or registration flow
2. Click `Continue with Google`
3. Choose account
4. Approve consent
5. First-time user goes to MFA setup
6. Returning user goes to MFA verify

### 12.5 Microsoft Login

Flow:

1. Open login or registration flow
2. Click `Continue with Microsoft`
3. Choose account
4. Sign in / consent
5. First-time user goes to MFA setup
6. Returning user goes to MFA verify

### 12.6 Email OTP

Used in:

- registration verification
- forgot password

### 12.7 SMS OTP

Used in:

- phone verification

Requires Twilio Verify to be configured.

### 12.8 Forgot Password

Flow:

1. Open [http://localhost:3000/auth/forgot-password](http://localhost:3000/auth/forgot-password)
2. Enter email
3. Receive email OTP
4. Verify OTP
5. Set new password
6. Active sessions are revoked

### 12.9 Route Protection

Current behavior:

- signed-out users cannot directly open protected dashboards
- contributor cannot open enterprise dashboard
- enterprise cannot open contributor dashboard

### 12.10 Logout

Current behavior:

- frontend clears local auth state
- backend session is revoked
- protected pages become inaccessible after logout

## 13. Recommended Review Order For A Senior

If someone is reviewing the developed work, this is the easiest order:

1. Verify backend health in Swagger
2. Verify frontend home page opens
3. Test manual contributor registration
4. Test MFA setup
5. Test logout
6. Test password login
7. Test forgot password
8. Test Google login
9. Test Microsoft login
10. Test route protection

## 14. Important Files For Review

### Frontend Auth Pages

- [src/app/auth/login/page.tsx](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/src/app/auth/login/page.tsx)
- [src/app/auth/mfa-setup/page.tsx](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/src/app/auth/mfa-setup/page.tsx)
- [src/app/auth/forgot-password/page.tsx](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/src/app/auth/forgot-password/page.tsx)
- [src/app/auth/register/page.tsx](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/src/app/auth/register/page.tsx)

### Frontend Registration Logic

- [src/app/auth/register/hooks/useRegistration.ts](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/src/app/auth/register/hooks/useRegistration.ts)
- [src/app/auth/register/enterprise/hooks/useEnterpriseRegistration.ts](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/src/app/auth/register/enterprise/hooks/useEnterpriseRegistration.ts)

### Frontend Auth State And Guards

- [src/lib/stores/app-auth-store.ts](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/src/lib/stores/app-auth-store.ts)
- [src/components/auth/auth-guard.tsx](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/src/components/auth/auth-guard.tsx)
- [src/components/layout/top-bar.tsx](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/src/components/layout/top-bar.tsx)

### Backend API And Services

- [backend/app/api/routes/auth.py](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/backend/app/api/routes/auth.py)
- [backend/app/services/auth_service.py](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/backend/app/services/auth_service.py)
- [backend/app/services/oauth_service.py](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/backend/app/services/oauth_service.py)
- [backend/app/services/otp_service.py](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/backend/app/services/otp_service.py)
- [backend/app/services/email_service.py](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/backend/app/services/email_service.py)
- [backend/app/models/auth.py](C:/Users/N7666/OneDrive%20-%20Glimmora%20International/Glimmora-Team-main/backend/app/models/auth.py)

## 15. Common Problems And Fixes

### Problem: `next is not recognized`

Fix:

```powershell
npm install
```

### Problem: `better-sqlite3` install fails on Windows

Fix:

- install Visual Studio Build Tools
- enable `Desktop development with C++`
- use Node `22 LTS`

### Problem: `citext` does not exist

Fix:

Run this in PostgreSQL:

```sql
CREATE EXTENSION IF NOT EXISTS citext;
```

### Problem: backend says module not found

Fix:

Make sure:

1. you are inside the `backend` folder
2. virtual environment is active
3. backend dependencies are installed

Run again:

```powershell
python -m pip install -e .
```

### Problem: Google login redirect mismatch

Fix:

Make sure both redirect URIs are added in Google Console:

```text
http://localhost:8000/api/v1/auth/oauth/google/callback
http://127.0.0.1:8000/api/v1/auth/oauth/google/callback
```

### Problem: Microsoft login tenant issue

Fix:

- use `MICROSOFT_TENANT_ID=common`
- check stale entries in `Enterprise applications`
- confirm the app registration supports multi-tenant/personal accounts if needed

## 16. Current Scope

This guide covers the developed local review build.

It is intended for:

- local development
- internal review
- feature demonstration

It is not yet a final production deployment guide.

## 17. Quick Start Summary

If someone already understands the basics, this is the short version:

1. Install Python 3.11+, Node 22, PostgreSQL, VS Build Tools
2. Create PostgreSQL DB `glimmora_auth`
3. Enable `citext`
4. Backend:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python -m app.db.init_db
uvicorn app.main:app
```

5. Frontend:

```powershell
npm install
npm run dev
```

6. Open:

- frontend: [http://localhost:3000](http://localhost:3000)
- backend docs: [http://localhost:8000/docs](http://localhost:8000/docs)

---

If you want, the next thing I can do is also create a shorter `SENIOR_REVIEW_CHECKLIST.md` with only the exact review scenarios and expected results, so your senior can validate the developed part even faster.
