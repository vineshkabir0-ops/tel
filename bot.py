import os
import telebot
import requests
import csv
import io
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# ================= SECURE CONFIG =================
BOT_TOKEN = os.getenv("BOT_TOKEN")        # Telegram token (secure)
API_KEY   = os.getenv("API_KEY")          # API key (secure)
ADMIN_ID  = 5885830322

API_URL = "https://api.igfollows.site/number-info-ind/"
YOUTUBE_LINK = "https://www.youtube.com/@Toxicexploit"

FORCE_CHANNELS = [
    {"name": "Terebox Admin", "username": "@tereboxbotadmin"},
    {"name": "Bot Admins", "username": "@botadminshere"},
    {"name": "Toxic Admin", "username": "@Toxicadminn"}
]

HIDE_WORDS = ["developer", "powered", "api"]

# ================= BOT =================
bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

USERS = set()
USAGE = {}
USER_DATA = {}

# ---------- Credit & Referral ----------
USER_CREDITS = {}
USER_REF = {}
FREE_CREDITS = 4          # 2 free searches
ADMIN_ACTION = {}

# ================= FORCE JOIN =================
def is_joined(uid):
    for ch in FORCE_CHANNELS:
        try:
            status = bot.get_chat_member(ch["username"], uid).status
            if status not in ("member", "administrator", "creator"):
                return False
        except:
            return False
    return True

def join_keyboard():
    kb = InlineKeyboardMarkup()
    for ch in FORCE_CHANNELS:
        kb.add(InlineKeyboardButton(f"🔔 Join {ch['name']}", url=f"https://t.me/{ch['username'][1:]}"))
    kb.add(InlineKeyboardButton("✅ Joined", callback_data="check_join"))
    return kb

def main_keyboard():
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton("➕🤖 Add Me In Group", url="https://t.me/ToxicosintsRobot?startgroup=true"))
    kb.row(
        InlineKeyboardButton("👨‍💻 Developer", url="https://t.me/Toxicadminn"),
        InlineKeyboardButton("🚨 Send Error", url="https://t.me/FindToMyName")
    )
    return kb

# ================= API FORMAT =================
def filter_response(api_data):
    text = "📱 <b>Number Information</b>\n\n"
    records = []

    if isinstance(api_data, dict):
        if isinstance(api_data.get("data"), list):
            records = api_data["data"]
        elif isinstance(api_data.get("result"), list):
            records = api_data["result"]
        else:
            records = [api_data]

    if not records:
        return "❌ <b>No data found</b>"

    for i, rec in enumerate(records, 1):
        text += f"━━━━━━━━━━━━━━━\n<b>📌 Record {i}</b>\n"
        for k, v in rec.items():
            if not v:
                continue
            low = (k + str(v)).lower()
            if any(h in low for h in HIDE_WORDS):
                continue
            key = k.replace("_", " ").title()
            text += f"<b>{key}:</b> <code>{v}</code>\n"

    text += f"\n━━━━━━━━━━━━━━━\n📺 <b>YouTube:</b> <a href='{YOUTUBE_LINK}'>Subscribe</a>"
    return text

# ================= START + REFERRAL =================
@bot.message_handler(commands=["start"])
def start(m):
    uid = m.chat.id
    USERS.add(uid)

    if uid not in USER_CREDITS:
        USER_CREDITS[uid] = FREE_CREDITS

    args = m.text.split()
    if len(args) == 2 and args[1].isdigit():
        ref = int(args[1])
        if ref != uid and uid not in USER_REF:
            USER_REF[uid] = ref
            USER_CREDITS.setdefault(ref, FREE_CREDITS)
            USER_CREDITS[ref] += 3
            try:
                bot.send_message(ref, "🎉 You earned 3 credits from referral")
            except:
                pass

    if not is_joined(uid):
        bot.send_message(uid, "🚫 Join all channels first", reply_markup=join_keyboard())
        return

    ref_link = f"https://t.me/{bot.get_me().username}?start={uid}"

    bot.send_message(
        uid,
        f"✅ Bot Active\n\n"
        f"💳 Credits: {USER_CREDITS[uid]}\n\n"
        f"👥 Refer & earn 3 credits:\n{ref_link}\n\n"
        f"Use:\n/num 9876543210",
        reply_markup=main_keyboard()
    )

@bot.callback_query_handler(func=lambda c: c.data == "check_join")
def check_join(c):
    if is_joined(c.from_user.id):
        bot.edit_message_text("✅ Access granted! Send /start", c.message.chat.id, c.message.message_id)
    else:
        bot.answer_callback_query(c.id, "❌ Join channels first", show_alert=True)

# ================= /num =================
@bot.message_handler(commands=["num"])
def num_lookup(m):
    uid = m.chat.id
    USERS.add(uid)

    if not is_joined(uid):
        bot.send_message(uid, "❌ Join channels first", reply_markup=join_keyboard())
        return

    USER_CREDITS.setdefault(uid, FREE_CREDITS)

    if USER_CREDITS[uid] < 2:
        ref_link = f"https://t.me/{bot.get_me().username}?start={uid}"
        bot.send_message(uid, f"❌ Not enough credits\nInvite:\n{ref_link}")
        return

    args = m.text.split()
    if len(args) != 2 or not args[1].isdigit():
        bot.send_message(uid, "Usage:\n/num 9876543210")
        return

    USER_CREDITS[uid] -= 2

    try:
        r = requests.get(API_URL, params={"num": args[1], "key": API_KEY}, timeout=15)
        data = r.json()
    except:
        bot.send_message(uid, "❌ API not responding")
        return

    USAGE[uid] = USAGE.get(uid, 0) + 1

    bot.send_message(
        uid,
        f"💳 Remaining Credits: {USER_CREDITS[uid]}\n\n" + filter_response(data),
        reply_markup=main_keyboard()
    )

# ================= ADMIN =================
@bot.message_handler(commands=["admin"])
def admin(m):
    if m.chat.id != ADMIN_ID:
        return

    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("📊 Stats", callback_data="stats"),
        InlineKeyboardButton("🏆 Leaderboard", callback_data="leaderboard"),
        InlineKeyboardButton("📁 CSV", callback_data="csv"),
        InlineKeyboardButton("➕ Add Credits", callback_data="add_credit"),
        InlineKeyboardButton("➖ Remove Credits", callback_data="remove_credit"),
        InlineKeyboardButton("📢 Broadcast", callback_data="broadcast")
    )
    bot.send_message(m.chat.id, "⚙️ Admin Panel", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data == "add_credit")
def ask_add_credit(c):
    ADMIN_ACTION[c.from_user.id] = "add"
    bot.send_message(c.message.chat.id, "Send: ChatID Credits\nExample: 5885830322 10")

@bot.callback_query_handler(func=lambda c: c.data == "remove_credit")
def ask_remove_credit(c):
    ADMIN_ACTION[c.from_user.id] = "remove"
    bot.send_message(c.message.chat.id, "Send: ChatID Credits\nExample: 5885830322 5")

@bot.message_handler(func=lambda m: m.chat.id == ADMIN_ID and m.chat.id in ADMIN_ACTION)
def process_credit(m):
    try:
        uid, amt = m.text.split()
        uid = int(uid); amt = int(amt)
    except:
        bot.send_message(m.chat.id, "Invalid format")
        return

    USER_CREDITS.setdefault(uid, 0)

    if ADMIN_ACTION[m.chat.id] == "add":
        USER_CREDITS[uid] += amt
        bot.send_message(m.chat.id, "Credits added")
    else:
        USER_CREDITS[uid] = max(0, USER_CREDITS[uid] - amt)
        bot.send_message(m.chat.id, "Credits removed")

    del ADMIN_ACTION[m.chat.id]

# ================= RUN =================
print("Bot Running Securely")
bot.infinity_polling()
