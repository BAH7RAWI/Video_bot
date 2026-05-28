import os
import telebot
import yt_dlp

TOKEN = "8454615011:AAEF9jfECyWNaqVhlqt2tLghLiskI3u-gsk"

bot = telebot.TeleBot(TOKEN)

DOWNLOAD_PATH = "downloads"
os.makedirs(DOWNLOAD_PATH, exist_ok=True)

user_state = {}   # المرحلة
user_url = {}     # الرابط


# ========== START MENU ==========
def main_menu():
    markup = telebot.types.InlineKeyboardMarkup()

    markup.add(
        telebot.types.InlineKeyboardButton("▶️ YouTube", callback_data="yt"),
        telebot.types.InlineKeyboardButton("🎵 TikTok", callback_data="tt"),
    )

    markup.add(
        telebot.types.InlineKeyboardButton("📸 Instagram", callback_data="ig"),
        telebot.types.InlineKeyboardButton("⚡ Auto Detect", callback_data="auto"),
    )

    return markup

ydl_opts = {
    "format": "best[height<=720]/best",
    "outtmpl": "downloads/video.%(ext)s",
    "merge_output_format": "mp4",
    "quiet": True,
    "nocheckcertificate": True,
    "geo_bypass": True,
    "retries": 3,
}

# ========== QUALITY MENU ==========
def quality_menu():
    markup = telebot.types.InlineKeyboardMarkup()

    markup.add(
        telebot.types.InlineKeyboardButton("🚀 Best", callback_data="best"),
        telebot.types.InlineKeyboardButton("HD 720p", callback_data="720"),
    )

    markup.add(
        telebot.types.InlineKeyboardButton("480p", callback_data="480"),
        telebot.types.InlineKeyboardButton("360p", callback_data="360"),
    )

    return markup


# ========== DOWNLOAD ==========
def download(url, fmt):
    ydl_opts = {
        "format": fmt,
        "outtmpl": f"{DOWNLOAD_PATH}/video.%(ext)s",
        "merge_output_format": "mp4",
        "quiet": True
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        file = ydl.prepare_filename(info)

    if not file.endswith(".mp4"):
        file = file.rsplit(".", 1)[0] + ".mp4"

    return file, info.get("title", "Video")


# ========== START ==========
@bot.message_handler(commands=['start'])
def start(msg):
    user_state[msg.chat.id] = "choose_platform"

    bot.send_message(
        msg.chat.id,
        "🎬 اختر المنصة:",
        reply_markup=main_menu()
    )


# ========== TEXT (URL INPUT) ==========
@bot.message_handler(func=lambda m: True)
def handle_text(msg):
    if user_state.get(msg.chat.id) == "waiting_url":
        user_url[msg.chat.id] = msg.text
        user_state[msg.chat.id] = "choose_quality"

        bot.send_message(
            msg.chat.id,
            "🎛️ اختر الجودة:",
            reply_markup=quality_menu()
        )


# ========== CALLBACK ==========
@bot.callback_query_handler(func=lambda call: True)
def callback(call):
    chat_id = call.message.chat.id

    # ===== PLATFORM =====
    if call.data in ["yt", "tt", "ig", "auto"]:
        user_state[chat_id] = "waiting_url"

        bot.edit_message_text(
            "📩 ابعت الرابط الآن:",
            chat_id,
            call.message.message_id
        )
        return

    # ===== QUALITY =====
    if call.data in ["best", "720", "480", "360"]:

        url = user_url.get(chat_id)

        if not url:
            bot.answer_callback_query(call.id, "ابعت الرابط الأول")
            return

        bot.edit_message_text("⏳ جاري التحميل...", chat_id, call.message.message_id)

        try:
            if call.data == "best":
                fmt = "best[ext=mp4]/best"
            else:
                fmt = f"bestvideo[height<={call.data}]+bestaudio/best"

            file, title = download(url, fmt)

            size = os.path.getsize(file) / (1024 * 1024)

            if size > 45:
                bot.send_message(chat_id, "❌ الفيديو كبير")
            else:
                with open(file, "rb") as f:
                    bot.send_video(chat_id, f, caption=title)

            os.remove(file)

        except Exception as e:
            bot.send_message(chat_id, f"❌ خطأ:\n{e}")


print("Bot running...")
bot.infinity_polling()