#========[ Telegram login config : sab kuch environment se aata hai ]=======
from os import environ
from dotenv import load_dotenv

#------------- [local testing ke liye config.env bhi padh leta hai (server ke env ko override nahi karta)]----------
load_dotenv("config.env")

#------------- [niche fake-example values hai, apni real values se replace karo]----------
API_ID    = int(environ.get("API_ID") or "23456789")
API_HASH  = environ.get("API_HASH") or "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6"
BOT_TOKEN = environ.get("BOT_TOKEN") or "6253142897:AAFakeToken_ExampleOnly1234567890abc"
