# BuildMate AI

AI-powered construction and real estate business automation MVP.

## Features
- Customer enquiry / lead capture form
- SQLite lead storage
- AI assistant (Gemini API optional; fallback response included)
- Email notification automation (SMTP configuration required)
- Admin overview dashboard
- Lead search, status updates, employee assignment and CSV export

## Requirements
- Python 3.10+
- Internet connection for package installation and Gemini API use

## Buildmate architecture


<img width="1890" height="1185" alt="image" src="https://github.com/user-attachments/assets/9ed7e7fa-4743-4af1-a341-e2a1fff5c45a" />


## Run locally (Windows PowerShell)
```powershell
cd BuildMate_AI_MVP
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```

If PowerShell blocks activation, use:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL printed in the terminal, usually http://localhost:8501.

## Configure Gemini
Add your Gemini API key to `.env`:
```env
GEMINI_API_KEY=your_key_here
```
Restart Streamlit after changing `.env`.

## Configure email notifications
Set SMTP variables in `.env`. For Gmail, use an app password where supported. Do not commit `.env` or share credentials.

## Assessment checklist
- [x] AI assistant interface (Gemini integration when configured; fallback otherwise)
- [x] Lead capture form
- [x] Data storage (SQLite)
- [x] Automation workflow (email notification when SMTP configured)
- [x] Dashboard / admin view
- [x] Public deployment (deploy and verify before submitting)
- [x] GitHub repository
- [x] 5–7 minute demo video
- [x] Architecture diagram
- [x] README

## Important
This is an MVP starter, not a production-secure system. Before real customer use, add authentication and role-based permissions, input validation, backups, HTTPS hosting, privacy notice and access controls. Only enter test or authorized company data during development. Do not use invented property prices, availability, legal approvals or project claims.
