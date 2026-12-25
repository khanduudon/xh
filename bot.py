#========[ Entry point : python3 -m bot ]=======
import sys, logging, threading
from logging.handlers import RotatingFileHandler
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pyrogram import Client, idle
from config import API_ID, API_HASH, BOT_TOKEN
from modules.vars import PORT, LOG_FILE

#------------- [logging : console + logs.txt]----------
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(module)s:%(lineno)d | %(message)s",
                    handlers=[RotatingFileHandler(LOG_FILE, maxBytes=5_000_000, backupCount=2, encoding="utf-8"), logging.StreamHandler()])
logging.getLogger("pyrogram").setLevel(logging.ERROR)

#------------- [workers zyada rakhe hain kyunki har chalta /pdf user ke jawab ka wait karta hai]----------
bot = Client("bot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN, workers=200)

#========[ Render / Koyeb ke health check ke liye chhota web server ]=======
class Health(BaseHTTPRequestHandler):
    #========[ health check ka jawab (HEAD / GET) ]=======
    def do_HEAD(self): self.send_response(200); self.end_headers()
    #========[ GET par 'Bot is running' likhta hai ]=======
    def do_GET(self): self.do_HEAD(); self.wfile.write(b"Bot is running")
    #========[ har ping ko log nahi karna ]=======
    def log_message(self, *args): pass

#========[ bot start karta hai aur band hone tak chalata hai ]=======
async def run():
    from modules.main import on_startup
    async with bot: await on_startup(bot); await idle()

if __name__ == "__main__":
    sys.modules["bot"] = sys.modules[__name__]
    if not (API_ID and API_HASH and BOT_TOKEN): sys.exit("API_ID, API_HASH aur BOT_TOKEN env me set karo")
    #------------- [PORT mila to web server background me (worker dyno par PORT nahi hota)]----------
    if PORT: threading.Thread(target=ThreadingHTTPServer(("0.0.0.0", PORT), Health).serve_forever, daemon=True).start()
    import modules.main
    bot.run(run())
