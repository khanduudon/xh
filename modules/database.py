#========[ MongoDB : users, stats, broadcast (DATABASE_URL khali ho to band) ]=======
import logging, datetime
from pyrogram import filters
from motor.motor_asyncio import AsyncIOMotorClient
from bot import bot
from modules.helpers import safe
from modules.vars import DATABASE_URL, DB_NAME, USER_DB_CHANNEL, OWNER

db = AsyncIOMotorClient(DATABASE_URL, serverSelectionTimeoutMS=5000)[DB_NAME] if DATABASE_URL else None

#========[ naye user ko save karta hai aur log channel me batata hai ]=======
async def add_user(user):
    if db is None: return
    try:
        new = await db.users.update_one({"id": user.id}, {"$setOnInsert": {"id": user.id, "join_date": datetime.date.today().isoformat()}}, upsert=True)
        if new.upserted_id and USER_DB_CHANNEL: await bot.send_message(USER_DB_CHANNEL, f"#𝐍𝐄𝐖𝐔𝐒𝐄𝐑\n\n𝐈𝐃: `{user.id}`\n𝐍𝐚𝐦𝐞: {user.mention}\n𝐔𝐬𝐞𝐫𝐧𝐚𝐦𝐞: @{user.username or 'N/A'}")
    except Exception as e: logging.warning(f"add_user fail: {e}")

#========[ private channel ka access hash save / load (restart ke baad kaam aata hai) ]=======
async def save_hash(username, channel_id, access_hash):
    if db is None: return False
    await db.channel_access_hashes.update_one({"bot_username": username, "channel_id": channel_id}, {"$set": {"access_hash": str(access_hash)}}, upsert=True)
    return True

#========[ channel ka saved access hash lata hai ]=======
async def get_hash(username, channel_id):
    doc = await db.channel_access_hashes.find_one({"bot_username": username, "channel_id": channel_id}) if db is not None else None
    return int(doc["access_hash"]) if doc else 0

#========[ /stats : kitne users hai ]=======
@bot.on_message(filters.command("stats") & filters.private & filters.user(OWNER))
async def stats(_, m):
    if db is None: return await m.reply_text("DATABASE_URL set nahi hai.", quote=True)
    await m.reply_text(f"**Total Users 📂:** `{await db.users.count_documents({})}`", quote=True)

#========[ /broadcast : reply wala message sab users ko bhejta hai ]=======
@bot.on_message(filters.command("broadcast") & filters.private & filters.user(OWNER))
async def broadcast(_, m):
    if db is None or not m.reply_to_message: return await m.reply_text("DB set karo aur kisi message par reply karke /broadcast bhejo.", quote=True)
    status, ok, fail = await m.reply_text("📢 Broadcast shuru...", quote=True), 0, 0
    #------------- [har user ko copy bhej rahe hai]----------
    async for user in db.users.find({}, {"id": 1}):
        try: await safe(m.reply_to_message.copy, user["id"]); ok += 1
        except Exception: fail += 1
    await status.edit_text(f"✅ Broadcast complete\n\nSuccess: `{ok}`\nFailed: `{fail}`")
