import os
import threading
import telebot
from flask import Flask

TOKEN = os.environ.get("BOT_TOKEN")
bot = telebot.TeleBot(TOKEN)

@bot.message_handler(content_types=['new_chat_members'])
def welcome(message):
    for member in message.new_chat_members:
        bot.reply_to(message, f"မင်္ဂလာပါ {member.first_name}! Group မှ ကြိုဆိုပါတယ်။")

@bot.message_handler(func=lambda message: True)
def auto_delete_links(message):
    if message.text and ("http://" in message.text or "https://" in message.text or "t.me/" in message.text):
        member = bot.get_chat_member(message.chat.id, message.from_user.id)
        if member.status not in ['administrator', 'creator']:
            bot.delete_message(message.chat.id, message.message_id)
            bot.send_message(message.chat.id, f"{message.from_user.first_name}၊ Group ထဲမှာ Link ပို့ခွင့်မရှိပါဘူး။")

app = Flask(__name__)

@app.route("/")
def home():
    return "Bot is alive!"

def run_bot():
    bot.infinity_polling()

if __name__ == "__main__":
    threading.Thread(target=run_bot, daemon=True).start()
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
