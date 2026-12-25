# PDF Tools Bot

Commands: `/start` `/help` `/pdf` `/chat` `/end` `/privacy`
Owner: `/log` `/restart` `/shell` `/chk` `/stats` `/broadcast` `/ban` `/unban`

## Structure
    bot.py              entry point (+ health check server)
    config.py           API_ID, API_HASH, BOT_TOKEN
    modules/vars.py     OWNER, CREDIT, channels, secrets, limits
    modules/main.py     /start aur owner commands
    modules/pdf_handler.py  /pdf menu aur flow
    modules/pdf_ops.py      PDF ka kaam
    modules/helpers.py      input, force-sub, dump
    modules/database.py     MongoDB, stats, broadcast
    modules/chat.py         live chat

## Env variables
Zaroori: `API_ID` `API_HASH` `BOT_TOKEN` `OWNER`
Optional: `CREDIT` `SUPPORT` `DATABASE_URL` `DB_NAME` `DUMP_CHANNEL` `USER_DB_CHANNEL` `FORCE_SUB_CHANNEL`
`MAX_FILE_SIZE_MB` (200) `TASK_COOLDOWN_SECONDS` (60) `PDF_WORKERS` (2) `ILOVEPDF_PUBLIC_KEY` `ILOVEPDF_SECRET_KEY`

## Deployment 

\### 🔗 Deploy Links

| Platform | Link |
|----------|------|
| **Heroku** | [![Deploy](https://www.herokucdn.com/deploy/button.svg)](https://www.heroku.com/deploy?template=https://github.com/bots-special/pdftools) |
| **Render** | [![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy) |
| **Koyeb** | [![Deploy to Koyeb](https://www.koyeb.com/static/images/deploy/button.svg)](https://app.koyeb.com/deploy) |
| **Railway** | [![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/new) |

---