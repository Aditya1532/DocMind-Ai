import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base directory
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Upload folder
UPLOAD_FOLDER = os.path.join(
    BASE_DIR,
    "uploads"
)

# JSON database files
DOCS_DB = os.path.join(BASE_DIR, "database", "docs.json")
USERS_DB = os.path.join(BASE_DIR, "database", "users.json")
HISTORY_DB = os.path.join(BASE_DIR, "database", "history.json")

# Local email fallback folder
OUTBOX_FOLDER = os.path.join(BASE_DIR, "outbox")

# Gemini API Key
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# SMTP Email Configuration
EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = 587
EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")

# Allowed upload extensions
ALLOWED_EXTENSIONS = {"py", "txt", "json", "md"}

# Flask Secret Key
SECRET_KEY = os.getenv("SECRET_KEY", "supersecretkey")
