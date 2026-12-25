#========[ Live chat : user <-> admin ]=======
import re, time, logging
from pyrogram import filters
from bot import bot
from modules.helpers import joined
from modules.database import add_user
from modules.vars import OWNER

sessions, banned = {}, set()   # sessions = {user_id: last message ka time}
IDLE = 300

#========[ 5 minute se purana chat session band maana jata hai ]=======
def active(uid): return time.time() - sessions.get(uid, 0) < IDLE

#========[ /chat : admin se baat shuru ]=======
@bot.on_message(filters.command("chat") & filters.private)
async def start_chat(_, m):
    user = m.from_user
    if not await joined(m): return
    if user.id in banned: return await m.reply_text("❌ Aap temporarily banned ho.", quote=True)
    await add_user(user)
    body = m.text.split(None, 1)[1] if len(m.command) > 1 else "(no message)"
    try: await bot.send_message(OWNER, f"📨 New chat from {user.mention}\n\n{body}\n\nCHAT_UID:{user.id}")
    except Exception as e: logging.error(f"chat fail: {e}"); return await m.reply_text("❌ Admin se contact nahi ho paya.", quote=True)
    sessions[user.id] = time.time()
    await m.reply_text("✅ Live chat shuru. Khatam karne ke liye /end bhejo.", quote=True)

#========[ /end : chat band ]=======
@bot.on_message(filters.command("end") & filters.private)
async def end_chat(_, m):
    if not active(m.from_user.id): return await m.reply_text("Koi active chat nahi hai.", quote=True)
    sessions.pop(m.from_user.id, None)
    await bot.send_message(OWNER, f"🛑 Chat ended by user {m.from_user.id}")
    await m.reply_text("Chat khatam. Thank you.", quote=True)

#========[ /ban aur /unban : chat se rokna (restart par reset) ]=======
@bot.on_message(filters.command(["ban", "unban"]) & filters.private & filters.user(OWNER))
async def ban_user(_, m):
    text = m.command[1] if len(m.command) > 1 else (m.reply_to_message and m.reply_to_message.text) or ""
    found = re.search(r"CHAT_UID:(\d+)|^(\d+)$", text)
    if not found: return await m.reply_text("Usage: /ban <user_id>", quote=True)
    uid, ban = int(found[1] or found[2]), m.command[0] == "ban"
    banned.add(uid) if ban else banned.discard(uid)
    await m.reply_text(f"User {uid} {'banned' if ban else 'unbanned'}.", quote=True)

#========[ admin ke reply ko user tak pahunchata hai ]=======
@bot.on_message(filters.private & filters.user(OWNER) & filters.reply & ~filters.regex("^/"))
async def admin_reply(_, m):
    found = re.search(r"CHAT_UID:(\d+)", (m.reply_to_message and m.reply_to_message.text) or "")
    if not found: return
    try: await m.copy(int(found[1]))
    except Exception as e: await m.reply_text(f"❌ Deliver nahi hua: {e}", quote=True)

#========[ user ke message ko admin tak forward karta hai ]=======
@bot.on_message(filters.private & ~filters.user(OWNER) & ~filters.regex("^/"))
async def user_message(_, m):
    uid = m.from_user.id
    if not active(uid) or uid in banned: return
    try:
        copied = await m.copy(OWNER)
        await bot.send_message(OWNER, f"From {m.from_user.mention}\nCHAT_UID:{uid}", reply_to_message_id=copied.id)
    except Exception as e: logging.error(f"chat forward: {e}"); return await m.reply_text("❌ Message forward nahi hua.", quote=True)
    sessions[uid] = time.time()
    await m.reply_text("message sent", quote=True)
