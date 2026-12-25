#========[ /pdf : menu, file lena, kaam chalana, result bhejna ]=======
import os, time, shutil, asyncio, logging, zipfile, tempfile
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from concurrent.futures.process import BrokenProcessPool
from pyrogram import filters
from bot import bot
from modules import pdf_ops as ops
from modules.helpers import ask, edit, delete, safe, joined, dump
from modules.database import add_user
from modules.vars import MAX_MB, COOLDOWN, WORKERS, DL, THUMB, OWNER, CREDIT

PDF, ALL = (".pdf",), (".pdf",) + ops.IMG + ops.TXT + ops.DOC
pool, slots = ProcessPoolExecutor(WORKERS), asyncio.Semaphore(WORKERS)
busy, last_run = set(), {}

#------------- [har tool : naam, allowed files, kai files?, extra sawal, function]----------
TOOLS = {
    "1":  ("📉 Compress PDF", PDF, False, None, ops.compress),
    "2":  ("🔗 Merge PDF", PDF, True, None, ops.merge),
    "3":  ("✂️ Split PDF", PDF, False, None, ops.split),
    "4":  ("🖼 Images → PDF", ops.IMG, True, None, ops.to_pdf),
    "5":  ("📝 Text → PDF", ops.TXT, True, None, ops.to_pdf),
    "6":  ("📄 Word docs → PDF", ops.DOC, True, None, ops.to_pdf),
    "7":  ("🔀 Mixed files → PDF", ALL, True, None, ops.to_pdf),
    "8":  ("🎯 Extract Pages", PDF, False, "Page range bhejo (e.g. `1-3,5` ya `all`)", ops.extract),
    "9":  ("🔐 Add Password", PDF, False, "Jo password lagana hai wo bhejo", ops.add_password),
    "10": ("🔓 Remove Password", PDF, False, "PDF ka current password bhejo", ops.remove_password),
    "11": ("🏷 Add Watermark", PDF, False, "Watermark text bhejo", ops.watermark),
    "12": ("📄 PDF → MS Word", PDF, False, None, ops.pdf_to_word),
    "13": ("📝 MS Word → PDF", ops.DOC, False, None, ops.to_pdf),
    "14": ("🔗 Add URL to PDF", PDF, False, "Poora http:// ya https:// URL bhejo", ops.link_add),
    "15": ("🚫 Remove URL from PDF", PDF, False, None, ops.link_remove),
    "16": ("🚫 Remove Matching Text", PDF, False, "Jo text har page se hatana hai wo bhejo", ops.text_remove),
}
MENU = ("🧰 ✨ **𝐏𝐃𝐅 𝐓𝐎𝐎𝐋𝐒 𝐃𝐀𝐒𝐇𝐁𝐎𝐀𝐑𝐃** ✨ 🧰\n\n👇 **Number bhejo** (rokne ke liye `cancel`):\n\n"
        + "\n".join(f"**[ {k} ]** {v[0]}" for k, v in TOOLS.items()))

#========[ zip ke andar se sirf allowed files nikalta hai (size limit ke saath) ]=======
def unzip(path, folder, exts, limit):
    with zipfile.ZipFile(path) as z:
        items = sorted((i for i in z.infolist() if i.filename.lower().endswith(exts)), key=lambda i: i.filename)
        if len(items) > 200 or sum(i.file_size for i in items) > limit: raise ValueError("ZIP bahut bada hai")
        outs = []
        for n, info in enumerate(items):
            outs.append(os.path.join(folder, f"z{n}_{os.path.basename(info.filename)[-80:]}"))
            with z.open(info) as src, open(outs[-1], "wb") as dst: shutil.copyfileobj(src, dst)
    return outs

#========[ user se ek ya kai files leta hai aur download karta hai ]=======
async def collect(m, folder, exts, multi):
    files, sources, total, uid = [], [], 0, m.from_user.id
    limit = float("inf") if uid == OWNER else MAX_MB * 1048576
    await safe(m.reply_text, f"📤 File bhejo ({', '.join(exts)})" + ("\nEk-ek karke ya ZIP me, ho jaye to `done` likho." if multi else ""), quote=True)
    while True:
        msg = await ask(m)
        if not msg: return None, []
        if multi and (msg.text or "").strip().lower() == "done": return files, sources
        media = msg.document or (msg.photo if ops.IMG[0] in exts else None)
        if not media: await msg.reply_text("❌ Sahi file bhejo" + (", ya `done` / `cancel`." if multi else " (ya `cancel`)."), quote=True); continue
        name = os.path.basename(getattr(media, "file_name", None) or f"img_{msg.id}.jpg")
        is_zip = multi and name.lower().endswith(".zip")
        #------------- [type aur size check ho raha hai]----------
        if not (is_zip or name.lower().endswith(exts)): await msg.reply_text("❌ Ye file type is tool me nahi chalta.", quote=True); continue
        if total + (media.file_size or 0) > limit: await msg.reply_text(f"❌ Limit {MAX_MB} MB hai.", quote=True); continue
        folder_n = os.path.join(folder, str(msg.id)); os.makedirs(folder_n, exist_ok=True)
        path = await msg.download(file_name=os.path.join(folder_n, name[-100:]))
        if not path: await msg.reply_text("❌ Download fail, dobara bhejo.", quote=True); continue
        total += media.file_size or 0
        try: new = unzip(path, folder_n, exts, limit * 3) if is_zip else [path]
        except (zipfile.BadZipFile, ValueError, RuntimeError) as e: await msg.reply_text(f"❌ ZIP fail: {e}", quote=True); continue
        files += new; sources.append(msg)
        if not multi: return files, sources
        await msg.reply_text(f"✅ Added: {len(files)} file(s). Aur bhejo ya `done`.", quote=True)

#========[ chune hue tool ka poora flow ]=======
async def run_tool(m, choice, folder):
    global pool
    title, exts, multi, question, func = TOOLS[choice]
    files, sources = await collect(m, folder, exts, multi)
    if not files: return await m.reply_text("❌ Koi file nahi mili. Cancelled.", quote=True)
    arg = ""
    if question:
        reply = await ask(m, question)
        if not (reply and reply.text): return await m.reply_text("❌ Cancelled.", quote=True)
        arg = reply.text if choice in ("9", "10") else reply.text.strip()
        if choice in ("9", "10"): await delete(reply)
    if choice in ("1", "12", "13"): await dump(sources[0], f"📥 Uploaded: {os.path.basename(files[0])}", m.from_user)
    #------------- [queue + processing : alag process me taaki bot atke nahi]----------
    status = await m.reply_text("⏳ Queue me hai..." if slots.locked() else f"⚙️ {title} chal raha hai...", quote=True)
    async with slots:
        await edit(status, f"⚙️ {title} chal raha hai...")
        #------------- [worker crash (RAM khatam) ho jaye to naya pool]----------
        try: out, note = await asyncio.get_running_loop().run_in_executor(pool, func, files, folder, arg)
        except BrokenProcessPool: pool = ProcessPoolExecutor(WORKERS); raise
    if not out: return await edit(status, note)
    await edit(status, "📤 Uploading...")
    caption = f"✅ **{title}**\n\n𝗢𝘂𝘁𝗽𝘂𝘁: `{os.path.basename(out)}`\n𝗦𝗶𝘇𝗲: `{os.path.getsize(out) / 1048576:.2f} MB`\n{note}\n\n𝐌𝐀𝐃𝐄 𝐖𝐈𝐓𝐇 ❤️ 𝐁𝐘 {CREDIT}"
    sent = await safe(m.reply_document, out, caption=caption, thumb=THUMB, quote=True)
    await dump(sent, caption, m.from_user); await delete(status)

#========[ /pdf command : lock, cooldown, cleanup sab yahin ]=======
@bot.on_message(filters.command("pdf") & filters.private)
async def pdf_command(_, m):
    uid = m.from_user.id
    if not await joined(m): return
    await add_user(m.from_user)
    if uid in busy: return await m.reply_text("⏳ Aapka ek PDF task pehle se chal raha hai.", quote=True)
    if (left := int(last_run.get(uid, 0) + COOLDOWN - time.monotonic())) > 0: return await m.reply_text(f"Spam mat karo, {left} second ruko.", quote=True)
    busy.add(uid); folder = None
    try:
        reply = await ask(m, MENU)
        choice = (reply.text or "").strip() if reply else ""
        if choice not in TOOLS: return await m.reply_text("❌ Cancelled / invalid option.", quote=True)
        last_run[uid] = time.monotonic(); os.makedirs(DL, exist_ok=True); folder = tempfile.mkdtemp(dir=DL)
        await run_tool(m, choice, folder)
    except ops.PasswordProtectedPDFError: await m.reply_text("🔒 PDF password protected hai, pehle option 10 use karo.", quote=True)
    except Exception as e: logging.exception("pdf task failed"); await m.reply_text(f"❌ Task fail ho gaya ({type(e).__name__}). File check karo ya admin ko batao.", quote=True)
    finally:
        busy.discard(uid)
        if folder: shutil.rmtree(folder, ignore_errors=True)
