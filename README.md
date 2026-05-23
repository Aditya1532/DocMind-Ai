# DocuMind AI

DocuMind AI is a Flask prototype that turns uploaded code, pull request notes, and deployment logs into structured technical documentation.

## Features

- Upload source files for analysis.
- Generate technical documentation and README-style summaries.
- Summarize pull request context.
- Analyze deployment logs.
- Store generated history locally.
- Send generated docs by email when SMTP is configured.
- Fall back to offline demo output when Gemini quota or email credentials are unavailable.

## Tech Stack

- Python
- Flask
- Google Gemini API
- HTML/CSS
- JSON file storage
- Gmail SMTP

## Setup

Create and activate a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Create a `.env` file from `.env.example`:

```powershell
copy .env.example .env
```

Add your Gemini API key and optional Gmail app password:

```env
GEMINI_API_KEY=your_gemini_api_key_here
EMAIL_USER=your_email@gmail.com
EMAIL_PASSWORD=your_gmail_app_password_here
SECRET_KEY=change_this_secret_key
```

## Run

```powershell
python app.py
```

Open:

```text
http://127.0.0.1:5000/
```

## Demo Notes

If Gemini quota is exhausted, DocuMind AI generates local fallback documentation so the prototype remains usable. If SMTP credentials are missing or rejected, the app saves a local email preview in the `outbox` folder.
