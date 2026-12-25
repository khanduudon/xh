#========[ Main : /start, /help, /privacy aur owner commands ]=======
import os, re, sys, shutil, asyncio, logging
from pyrogram import filters
from bot import bot
from modules import chat, database, pdf_handler
from modules.helpers import joined, ask
from modules.vars import OWNER, CREDIT, SUPPORT, DL, ROOT, LOG_FILE, RESTART_FILE, DUMP_CHANNEL, USER_DB_CHANNEL, FORCE_SUB

owner = filters.private & filters.user(OWNER)

START = """✨ ━━━━━━━━━━━━━━━━━━━ ✨
  👋 𝗛𝗲𝘆 {name}!
✨ ━━━━━━━━━━━━━━━━━━━ ✨

🚀 𝗪𝗲𝗹𝗰𝗼𝗺𝗲 𝘁𝗼 𝗣𝗗𝗙 𝗘𝗹𝗶𝘁𝗲 𝗧𝗼𝗼𝗹𝗸𝗶𝘁 — your all-in-one document assistant! 📄⚡️

◈ ━━━━━━━━━━━━━━ ◈
  🌟 𝗪𝗛𝗔𝗧 𝗜 𝗖𝗔𝗡 𝗗𝗢:
◈ ━━━━━━━━━━━━━━ ◈
ᯓ➤ ⚡️ Fast PDF Merging & Splitting
ᯓ➤ 📉 High-Quality Compression
ᯓ➤ 🔐 Password Protection & Unlocking
ᯓ➤ 🔄 Seamless Format Conversions

🛠 • Type `/pdf` to explore the toolbox 🧰
• Type `/help` if you need a hand 🆘
━━━━━━━━━━━━━━━━━━━━━
📬 𝗦𝘂𝗽𝗽𝗼𝗿𝘁: {support}
𝐌𝐚𝐝𝐞 𝐁𝐲: {credit}"""

HELP = """✨ 💠 𝐏𝐃𝐅 𝐄𝐋𝐈𝐓𝐄 𝐓𝐎𝐎𝐋𝐊𝐈𝐓 💠 ✨

🔹 /pdf — Tool Dashboard 🧰
🔹 /chat — Admin se baat (/end se band)
🔹 /privacy — Privacy policy
🔹 /log /restart /shell /chk /stats /broadcast /ban /unban — Owner only

💡 Merge karte waqt files usi order me bhejo jis order me jodni hai.
📬 Support: {support}"""

PRIVACY = """🔐 𝐏𝐑𝐈𝐕𝐀𝐂𝐘 & 𝐒𝐄𝐂𝐔𝐑𝐈𝐓𝐘 🔐

📂 Files sirf processing ke liye server par rehti hai, task khatam hote hi delete ho jati hai.
🗂 Bot owner ne log channel lagaya ho to files ki copy wahan ja sakti hai.
📊 Logs me sirf errors aur timestamps rakhe jate hai.
✉️ Data removal ke liye owner se contact karo: {support}"""

#========[ /start, /help, /privacy ]=======
@bot.on_message(filters.command(["start", "help", "privacy", "policy"]) & filters.private)
async def info_commands(_, m):
    if not await joined(m): return
    await database.add_user(m.from_user)
    text = {"start": START, "help": HELP}.get(m.command[0].lower(), PRIVACY)
    await m.reply_text(text.format(name=m.from_user.first_name or "User", support=SUPPORT, credit=CREDIT), quote=True)

#========[ /log : logs file bhejta hai ]=======
@bot.on_message(filters.command("log") & owner)
async def send_log(_, m):
    if os.path.exists(LOG_FILE): await m.reply_document(LOG_FILE, quote=True)

#========[ /restart : bot ko dobara start karta hai ]=======
@bot.on_message(filters.command("restart") & owner)
async def restart(_, m):
    msg = await m.reply_text("♻️ Restarting...", quote=True)
    with open(RESTART_FILE, "w") as f: f.write(f"{msg.chat.id} {msg.id}")
    pdf_handler.pool.shutdown(wait=False, cancel_futures=True)
    os.chdir(ROOT); os.execl(sys.executable, sys.executable, "-m", "bot")

#========[ /shell : server par command chalata hai (sirf owner) ]=======
@bot.on_message(filters.command("shell") & owner)
async def shell(_, m):
    if len(m.command) < 2: return await m.reply_text("**Usage:** `/shell ls -la`", quote=True)
    proc = await asyncio.create_subprocess_shell(m.text.split(None, 1)[1], stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    result = (await proc.communicate())[0].decode(errors="replace").strip() or "(no output)"
    if len(result) <= 3500: return await m.reply_text(f"```\n{result}\n```", quote=True)
    with open(out := os.path.join(ROOT, "output.txt"), "w") as f: f.write(result)
    await m.reply_document(out, quote=True); os.remove(out)

#========[ /chk : channel ki detail aur access hash save ]=======
@bot.on_message(filters.command(["chk", "gethash"]) & owner)
async def check_channel(_, m):
    reply = await ask(m, "Channel ka post link ya @username ya ID bhejo")
    if not (reply and reply.text): return
    target = reply.text.strip()
    if link := re.search(r"t\.me/c/(\d+)", target): target = int(f"-100{link[1]}")
    elif target.lstrip("-").isdigit(): target = int(target)
    try:
        info = await bot.get_chat(target); peer = await bot.resolve_peer(info.id)
        saved = await database.save_hash(bot.me.username, info.id, getattr(peer, "access_hash", 0))
        await m.reply_text(f"**Title:** {info.title}\n**Username:** @{info.username}\n**ID:** `{info.id}`\n**Hash saved:** {'✅' if saved else '❌ (DB nahi hai)'}", quote=True)
    except Exception as e: await m.reply_text(f"❌ Channel access nahi hua: {e}", quote=True)

#========[ bot start hote hi : cleanup, restart message, channel peers ]=======
async def on_startup(app):
    shutil.rmtree(DL, ignore_errors=True)
    #------------- [restart wala message update]----------
    if os.path.exists(RESTART_FILE):
        with open(RESTART_FILE) as f: chat_id, msg_id = map(int, f.read().split())
        os.remove(RESTART_FILE)
        try: await app.edit_message_text(chat_id, msg_id, "✅ Restarted Successfully!")
        except Exception as e: logging.warning(f"restart msg: {e}")
    #------------- [private channels ke saved access hash wapas load]----------
    for cid in {DUMP_CHANNEL, USER_DB_CHANNEL, *(int(c) for c in FORCE_SUB if c.startswith("-100"))} - {0}:
        try:
            if access := await database.get_hash(app.me.username, cid): await app.storage.update_peers([(cid, access, "channel", None, None)])
        except Exception as e: logging.warning(f"peer restore {cid}: {e}")
    logging.info(f"<--- @{app.me.username} Started --->")
