#========[ Common helpers : user se input, message, force-sub ]=======
import asyncio, logging
from pyrogram import filters, StopPropagation
from pyrogram.errors import FloodWait, UserNotParticipant
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot import bot
from modules.vars import TIMEOUT, FORCE_SUB, DUMP_CHANNEL, OWNER

waiting = {}   # {(chat_id, user_id): future}

#========[ FloodWait aaye to ruk kar dobara try karta hai ]=======
async def safe(func, *args, **kwargs):
    while True:
        try: return await func(*args, **kwargs)
        except FloodWait as e: await asyncio.sleep(e.value + 1)

#========[ status message edit / delete : fail ho to bhi bot na ruke ]=======
async def edit(msg, text):
    try: await safe(msg.edit_text, text)
    except Exception as e: logging.debug(f"edit fail: {e}")

#========[ message delete, fail ho to chup ]=======
async def delete(msg):
    try: await msg.delete()
    except Exception: pass

#========[ user ke agle message ka wait, timeout ya 'cancel' par None ]=======
async def ask(m, prompt=None):
    key = (m.chat.id, m.from_user.id); future = waiting[key] = asyncio.get_running_loop().create_future()
    if prompt: await safe(m.reply_text, prompt, quote=True)
    try: reply = await asyncio.wait_for(future, TIMEOUT)
    except asyncio.TimeoutError: return None
    finally:
        if waiting.get(key) is future: del waiting[key]
    return None if (reply.text or "").strip().lower() == "cancel" else reply

#========[ jiska jawab chahiye uska message pakadta hai (baaki handlers se pehle) ]=======
@bot.on_message(filters.private, group=-1)
async def catch_input(_, m):
    future = waiting.get((m.chat.id, m.from_user.id)) if m.from_user else None
    if not future or future.done() or (m.text or "").startswith("/"): return
    future.set_result(m); raise StopPropagation

#========[ force subscribe check : join nahi kiya to button bhejta hai ]=======
async def joined(m):
    buttons = []
    for ch in FORCE_SUB if m.from_user.id != OWNER else []:
        try:
            chat = await bot.get_chat(int(ch) if ch.startswith("-100") else ch.lstrip("@"))
            try: member = await chat.get_member(m.from_user.id)
            except UserNotParticipant: buttons.append([InlineKeyboardButton(chat.title, url=f"https://t.me/{chat.username}" if chat.username else chat.invite_link)]); continue
            if member.status.name == "BANNED": await m.reply_text("You are banned from using this bot.", quote=True); return False
        except Exception as e: logging.error(f"force-sub {ch}: {e}")
    if buttons: await m.reply_text("You need to join our channel to use me.", quote=True, reply_markup=InlineKeyboardMarkup(buttons))
    return not buttons

#========[ file ki copy dump channel me bhejta hai ]=======
async def dump(msg, caption, user):
    if not (DUMP_CHANNEL and msg): return
    try: await safe(msg.copy, DUMP_CHANNEL, caption=f"{caption[:850]}\n𝗜𝗗: {user.id}\n𝗡𝗮𝗺𝗲: {user.mention}")
    except Exception as e: logging.error(f"dump fail: {e}")
