#========[ Bot ke saare constants : kahin bhi `from modules.vars import OWNER, CREDIT` ]=======
from os import environ, path
from config import API_ID, API_HASH, BOT_TOKEN

#========[ env se number padhta hai, khali ho to default ]=======
def num(key, default=0): return int(environ.get(key) or default)

#------------- [owner, credit aur support — apni values se replace karo]----------
OWNER         = num("OWNER", environ.get("OWNER_ID") or "7840239156")
CREDIT        = environ.get("CREDIT") or "『 ADMIN 』"
SUPPORT       = environ.get("SUPPORT") or "@telegram"

#------------- [channels : -100 se shuru hoti hai, 0 ya khali matlab band]----------
DUMP_CHANNEL    = num("DUMP_CHANNEL", "-1001958473620")
USER_DB_CHANNEL = num("USER_DB_CHANNEL", "-1001958473621")
FORCE_SUB       = environ.get("FORCE_SUB_CHANNEL", "-1005742678643").split()

#------------- [database aur secrets — apni real keys daalo]----------
DATABASE_URL    = environ.get("DATABASE_URL") or "mongodb+srv://username:password@cluster0.abcde.mongodb.net/?retryWrites=true&w=majority"
DB_NAME         = environ.get("DB_NAME") or "pdfbot"
ILOVEPDF_PUBLIC = environ.get("ILOVEPDF_PUBLIC_KEY") or "project_public_1a2b3c4d5e6f7890abcd1234ef567890_ab12cd34ef567890ab12cd34ef567890"
ILOVEPDF_SECRET = environ.get("ILOVEPDF_SECRET_KEY") or "secret_key_1a2b3c4d5e6f7890abcd1234ef567890_ab12cd34ef567890ab12cd34ef567890"

#------------- [limits]----------
MAX_MB    = num("MAX_FILE_SIZE_MB", 200)
COOLDOWN  = num("TASK_COOLDOWN_SECONDS", 60)
WORKERS   = num("PDF_WORKERS", 2)
TIMEOUT   = 300
PORT      = num("PORT")

#------------- [paths]----------
ROOT  = path.dirname(path.dirname(path.abspath(__file__)))
DL    = path.join(ROOT, "downloads")
THUMB = path.join(ROOT, "modules", "thumb.jpg")
LOG_FILE, RESTART_FILE = path.join(ROOT, "logs.txt"), path.join(ROOT, ".restartmsg")
