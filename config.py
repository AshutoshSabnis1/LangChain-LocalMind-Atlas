import os  # used for folders and file paths
from dotenv import load_dotenv  # used to load values from .env

load_dotenv()  # load environment variables

BASE_DIR = "data"  # main data folder
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")  # where uploaded PDFs are saved
INDEX_DIR = os.path.join(BASE_DIR, "faiss_index")  # where FAISS indexes are saved
DB_PATH = os.path.join(BASE_DIR, "metadata.sqlite")  # SQLite database path

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")  # SMTP server host
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))  # SMTP port
SMTP_USER = os.getenv("SMTP_USER", "")  # email used to send OTP
SMTP_PASS = os.getenv("SMTP_PASS", "")  # app password for SMTP
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER)  # sender email

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")  # local chat model
EMBED_MODEL = os.getenv("EMBED_MODEL", "mxbai-embed-large")  # embedding model

os.makedirs(BASE_DIR, exist_ok=True)  # create base folder if missing
os.makedirs(UPLOAD_DIR, exist_ok=True)  # create uploads folder if missing
os.makedirs(INDEX_DIR, exist_ok=True)  # create index folder if missing