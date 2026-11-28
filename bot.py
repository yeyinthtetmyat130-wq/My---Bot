import os
import re
import json
from threading import Thread
from flask import Flask
import telebot

TOKEN = os.environ.get("BOT_TOKEN")
bot = telebot.TeleBot(TOKEN)

# Render Keep-Alive Server
app = Flask(__name__)

@app.route("/")
def home():
    return "Bot is alive!"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

# Filter များကို JSON file ဖြင့် သိမ်းဆည်းခြင်း
FILTERS_FILE = "filters.json"

def load_filters():
    if os.path.exists(FILTERS_FILE):
        with open(FILTERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_filters(data):
    with open(FILTERS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

filters_data = load_filters()

def is_admin(chat_id, user_id):
    try:
        member = bot.get_chat_member(chat_id, user_id)
        return member.status in ["administrator", "creator"]
    except Exception:
        return False

# Member အသစ်ဝင်လျှင် ကြိုဆိုစာ ပို့ခြင်း
@bot.message_handler(content_types=["new_chat_members"])
def welcome_new_member(message):
    for new_user in message.new_chat_members:
        name = new_user.first_name or "Member"
        bot.reply_to(message, f"မင်္ဂလာပါ {name}! Group မှ ကြိုဆိုပါတယ်။")

# Admin မှ /filter စကားလုံး ပြန်ဖြေစာ သိမ်းခြင်း
@bot.message_handler(commands=["filter"])
def add_filter(message):
    if message.chat.type == "private":
        bot.reply_to(message, "ဒီ Command ကို Group ထဲမှာသာ သုံးနိုင်ပါတယ်။")
        return
    if not is_admin(message.chat.id, message.from_user.id):
        bot.reply_to(message, "Filter ထည့်ဖို့ Group Admin ဖြစ်ရပါမယ်။")
        return

    chat_key = str(message.chat.id)
    filters_data.setdefault(chat_key, {})

    if message.reply_to_message and message.reply_to_message.text:
        parts = message.text.split(maxsplit=1)
        if len(parts) < 2:
            bot.reply_to(message, "အသုံးပြုနည်း: Reply ပြီး `/filter စကားလုံး` ဟု ရိုက်ပါ။")
            return
        keyword = parts[1].strip().lower()
        reply_text = message.reply_to_message.text
    else:
        parts = message.text.split(maxsplit=2)
        if len(parts) < 3:
            bot.reply_to(
                message,
                "အသုံးပြုနည်း:\n"
                "• `/filter စကားလုံး ပြန်ဖြေစာ`\n"
                "• သို့မဟုတ် စာတစ်ခုကို Reply လုပ်ပြီး `/filter စကားလုံး`"
            )
            return
        keyword = parts[1].strip().lower()
        reply_text = parts[2]

    filters_data[chat_key][keyword] = reply_text
    save_filters(filters_data)
    bot.reply_to(message, f"✅ `{keyword}` အတွက် Filter သိမ်းပြီးပါပြီ။", parse_mode="Markdown")

# Admin မှ /stop ဖြင့် Filter ဖျက်ခြင်း
@bot.message_handler(commands=["stop"])
def remove_filter(message):
    if message.chat.type == "private":
        return
    if not is_admin(message.chat.id, message.from_user.id):
        bot.reply_to(message, "Filter ဖျက်ဖို့ Group Admin ဖြစ်ရပါမယ်။")
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        bot.reply_to(message, "အသုံးပြုနည်း: `/stop စကားလုံး`")
        return

    keyword = parts[1].strip().lower()
    chat_key = str(message.chat.id)

    if chat_key in filters_data and keyword in filters_data[chat_key]:
        del filters_data[chat_key][keyword]
        save_filters(filters_data)
        bot.reply_to(message, f"🗑️ `{keyword}` Filter ကို ဖျက်လိုက်ပါပြီ။", parse_mode="Markdown")
    else:
        bot.reply_to(message, "အဲဒီ Filter စကားလုံး မရှိပါဘူး။")

# သိမ်းထားသော Filter စာရင်း ကြည့်ခြင်း
@bot.message_handler(commands=["filters"])
def list_filters(message):
    if message.chat.type == "private":
        return
    chat_key = str(message.chat.id)
    chat_filters = filters_data.get(chat_key, {})
    if not chat_filters:
        bot.reply_to(message, "ဒီ Group မှာ Filter မရှိသေးပါဘူး။")
        return
    items = "\n".join([f"• `{k}`" for k in chat_filters.keys()])
    bot.reply_to(message, f"📋 သိမ်းထားတဲ့ Filter များ:\n{items}", parse_mode="Markdown")

# Link ဖျက်ခြင်း နှင့် Filter စကားလုံး ကိုက်ညီလျှင် ပြန်ဖြေခြင်း
@bot.message_handler(func=lambda m: True, content_types=["text"])
def handle_group_text(message):
    if message.chat.type == "private":
        return

    text = message.text or ""
    user_is_admin = is_admin(message.chat.id, message.from_user.id)

    # 1. Admin မဟုတ်သူ Link ပို့လျှင် ဖျက်ခြင်း
    if not user_is_admin and re.search(r"(https?://\S+|t\.me/\S+|www\.\S+)", text, re.IGNORECASE):
        try:
            bot.delete_message(message.chat.id, message.message_id)
            bot.send_message(message.chat.id, f"⚠️ {message.from_user.first_name}၊ Group ထဲမှာ Link ပို့ခွင့် မရှိပါ။")
            return
        except Exception:
            pass

    # 2. Command မဟုတ်လျှင် Filter စကားလုံးများနှင့် တိုက်စစ်ပြီး ပြန်ဖြေခြင်း
    if not text.startswith("/"):
        chat_key = str(message.chat.id)
        chat_filters = filters_data.get(chat_key, {})
        lower_text = text.lower()
        for keyword, reply_text in chat_filters.items():
            if keyword in lower_text:
                bot.reply_to(message, reply_text)
                break

if __name__ == "__main__":
    Thread(target=run_flask, daemon=True).start()
    bot.infinity_polling(skip_pending=True)
