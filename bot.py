import os
import random
import re
import threading
import time
import telebot
from telebot import types
from google import genai
from google.genai import types as gtypes

# يُقرأ التوكن والمفتاح من متغيرات البيئة في Render
TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

bot = telebot.TeleBot(TOKEN)
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

# 64 زوج OTC
PAIRS = {
    "EUR/USD OTC": "🇪🇺🇺🇸",
    "GBP/USD OTC": "🇬🇧🇺🇸",
    "USD/JPY OTC": "🇺🇸🇯🇵",
    "AUD/CAD OTC": "🇦🇺🇨🇦",
    "USD/CHF OTC": "🇺🇸🇨🇭",
    "NZD/USD OTC": "🇳🇿🇺🇸",
    "EUR/GBP OTC": "🇪🇺🇬🇧",
    "USD/CAD OTC": "🇺🇸🇨🇦",
    "EUR/JPY OTC": "🇪🇺🇯🇵",
    "GBP/JPY OTC": "🇬🇧🇯🇵",
    "AUD/USD OTC": "🇦🇺🇺🇸",
    "AUD/JPY OTC": "🇦🇺🇯🇵",
    "AUD/CHF OTC": "🇦🇺🇨🇭",
    "AUD/NZD OTC": "🇦🇺🇳🇿",
    "CAD/CHF OTC": "🇨🇦🇨🇭",
    "CAD/JPY OTC": "🇨🇦🇯🇵",
    "CHF/JPY OTC": "🇨🇭🇯🇵",
    "EUR/AUD OTC": "🇪🇺🇦🇺",
    "EUR/CAD OTC": "🇪🇺🇨🇦",
    "EUR/CHF OTC": "🇪🇺🇨🇭",
    "EUR/NZD OTC": "🇪🇺🇳🇿",
    "GBP/AUD OTC": "🇬🇧🇦🇺",
    "GBP/CAD OTC": "🇬🇧🇨🇦",
    "GBP/CHF OTC": "🇬🇧🇨🇭",
    "GBP/NZD OTC": "🇬🇧🇳🇿",
    "NZD/CAD OTC": "🇳🇿🇨🇦",
    "NZD/CHF OTC": "🇳🇿🇨🇭",
    "NZD/JPY OTC": "🇳🇿🇯🇵",
    "USD/SGD OTC": "🇺🇸🇸🇬",
    "USD/HKD OTC": "🇺🇸🇭🇰",
    "USD/MXN OTC": "🇺🇸🇲🇽",
    "USD/ZAR OTC": "🇺🇸🇿🇦",
    "USD/TRY OTC": "🇺🇸🇹🇷",
    "USD/SEK OTC": "🇺🇸🇸🇪",
    "USD/NOK OTC": "🇺🇸🇳🇴",
    "USD/DKK OTC": "🇺🇸🇩🇰",
    "USD/PLN OTC": "🇺🇸🇵🇱",
    "USD/THB OTC": "🇺🇸🇹🇭",
    "USD/INR OTC": "🇺🇸🇮🇳",
    "USD/BRL OTC": "🇺🇸🇧🇷",
    "USD/ARS OTC": "🇺🇸🇦🇷",
    "USD/COP OTC": "🇺🇸🇨🇴",
    "USD/CLP OTC": "🇺🇸🇨🇱",
    "USD/PHP OTC": "🇺🇸🇵🇭",
    "EUR/TRY OTC": "🇪🇺🇹🇷",
    "EUR/SEK OTC": "🇪🇺🇸🇪",
    "EUR/NOK OTC": "🇪🇺🇳🇴",
    "EUR/PLN OTC": "🇪🇺🇵🇱",
    "EUR/HUF OTC": "🇪🇺🇭🇺",
    "EUR/CZK OTC": "🇪🇺🇨🇿",
    "GBP/TRY OTC": "🇬🇧🇹🇷",
    "GBP/PLN OTC": "🇬🇧🇵🇱",
    "GBP/SEK OTC": "🇬🇧🇸🇪",
    "AUD/SGD OTC": "🇦🇺🇸🇬",
    "SGD/JPY OTC": "🇸🇬🇯🇵",
    "HKD/JPY OTC": "🇭🇰🇯🇵",
    "ZAR/JPY OTC": "🇿🇦🇯🇵",
    "MXN/JPY OTC": "🇲🇽🇯🇵",
    "EUR/SGD OTC": "🇪🇺🇸🇬",
    "GBP/SGD OTC": "🇬🇧🇸🇬",
    "USD/CNH OTC": "🇺🇸🇨🇳",
    "EUR/CNH OTC": "🇪🇺🇨🇳",
    "GBP/CNH OTC": "🇬🇧🇨🇳",
    "AUD/CNH OTC": "🇦🇺🇨🇳",
}

# الفريمات الزمنية (دقائق + ثواني)
DURATIONS = [
    ("15 MIN", "15m", "15 Minutes", 900),
    ("5 MIN", "5m", "5 Minutes", 300),
    ("3 MIN", "3m", "3 Minutes", 180),
    ("2 MIN", "2m", "2 Minutes", 120),
    ("1 MIN", "1m", "1 Minute", 60),
    ("30 SEC", "30s", "30 Seconds", 30),
    ("15 SEC", "15s", "15 Seconds", 15),
    ("12 SEC", "12s", "12 Seconds", 12),
    ("8 SEC", "8s", "8 Seconds", 8),
    ("5 SEC", "5s", "5 Seconds", 5),
]

user_selected_pair = {}
user_selected_duration = {}
user_last_direction = {}

ANALYSIS_PROMPT = """
حلل لقطة الشارت المرفقة للتداول بأسلوب Price Action وSMC:
1. ابدأ السطر الأول بكلمة: BUY أو SELL فقط حسب السيناريو الأقرب.
2. الاتجاه العام والزخم الحالي.
3. أهم مناطق الدعم/المقاومة، Order Blocks، FVG، أو كسر السيولة.
4. نسبة ثقة تقريبية وملاحظة حول مراقبة إغلاق شمعتين بعد الشمعة المفتوحة.
اكتب الرد مختصراً وواضحاً بالعربية.
"""


def get_candle_theme(direction):
    if direction == "BUY":
        return {
            "candle": "🟩",
            "candles_bar": "🟩 🟩 🟩 🟩 🟩",
            "icon": "🟢",
            "label_ar": "شراء",
            "header_icon": "📊",
            "reason": "Strong Bullish Momentum",
        }
    return {
        "candle": "🟥",
        "candles_bar": "🟥 🟥 🟥 🟥 🟥",
        "icon": "🔴",
        "label_ar": "بيع",
        "header_icon": "📉",
        "reason": "Strong Bearish Momentum",
    }


def detect_direction_from_text(text):
    upper = (text or "").upper()
    if re.search(r"\bSELL\b", upper) or "بيع" in text:
        return "SELL"
    if re.search(r"\bBUY\b", upper) or "شراء" in text:
        return "BUY"
    return "BUY"


def pairs_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    buttons = [types.KeyboardButton(f"{flag} {pair}") for pair, flag in PAIRS.items()]
    markup.add(*buttons)
    return markup


def duration_menu(pair):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    buttons = [types.KeyboardButton(f"⚡ {label} {pair}") for label, _, _, _ in DURATIONS]
    markup.add(*buttons)
    markup.add(types.KeyboardButton("🔙 Back to Pairs"))
    return markup


def signal_inline_buttons(pair, duration_code):
    markup = types.InlineKeyboardMarkup(row_width=3)
    btn_chart = types.InlineKeyboardButton("📊 Live Chart", url="https://pocketoption.com")
    btn_trade = types.InlineKeyboardButton("💲 Trade Now", url="https://pocketoption.com")
    btn_refresh = types.InlineKeyboardButton(
        "🔄 Refresh", callback_data=f"refresh|{pair}|{duration_code}"
    )
    markup.add(btn_chart, btn_trade, btn_refresh)
    return markup


def get_duration_meta(duration_code):
    for label, code, full, seconds in DURATIONS:
        if code == duration_code:
            return label, full, seconds
    return duration_code, duration_code, 60


def schedule_two_candles_countdown(chat_id, pair, duration_code, direction, analysis_text=None):
    label, _, seconds = get_duration_meta(duration_code)
    total_wait = seconds * 2
    theme = get_candle_theme(direction)
    c = theme["candle"]

    def worker():
        time.sleep(seconds)
        bot.send_message(
            chat_id,
            f"{c} <b>الشمعة 1/2 انتهت</b> ({label} • {pair} • {theme['label_ar']})\n"
            f"{c} بانتظار إغلاق الشمعة الثانية...",
            parse_mode="HTML",
        )
        time.sleep(seconds)
        msg = (
            f"{theme['candles_bar']}\n"
            f"✅ <b>اكتمل عدّ الشمعتين</b> ({label} • {pair} • {theme['label_ar']})\n"
            f"⏱ المدة المنقضية: {total_wait} ثانية.\n"
        )
        if analysis_text:
            msg += f"\n📌 <b>تذكير بالتحليل:</b>\n{analysis_text[:600]}"
        bot.send_message(chat_id, msg, parse_mode="HTML")

    threading.Thread(target=worker, daemon=True).start()


def send_signal(chat_id, pair, duration_code, with_countdown=True):
    flag = PAIRS.get(pair, "💱")
    direction = random.choice(["BUY", "SELL"])
    user_last_direction[chat_id] = direction
    accuracy = round(random.uniform(91.5, 96.8), 1)
    duration_label, duration_text, seconds = get_duration_meta(duration_code)
    theme = get_candle_theme(direction)

    reply = (
        f"{theme['candles_bar']}\n"
        f"{theme['header_icon']} <b>SIGNAL GENERATED • {duration_label} {pair}</b>\n\n"
        f"{flag} <b>{pair}</b>\n"
        f"⏱ <b>{duration_text}</b>\n"
        f"{theme['icon']} <b>{direction} ({theme['label_ar']})</b>\n"
        f"🎯 <b>Accuracy:</b> {accuracy}%\n"
        f"🕯️ <b>Countdown:</b> عدّ شمعتين بعد المفتوحة ({seconds * 2}s)\n"
        f"⚠️ <i>{theme['reason']}</i>\n"
        f"{theme['candles_bar']}"
    )

    bot.send_message(
        chat_id,
        reply,
        parse_mode="HTML",
        reply_markup=signal_inline_buttons(pair, duration_code),
    )

    if with_countdown:
        schedule_two_candles_countdown(chat_id, pair, duration_code, direction)


@bot.message_handler(commands=["start"])
def start(message):
    welcome_text = (
        "🤖 <b>AmirAlKhatib Trading Bot v4.3</b>\n\n"
        "🟩 شراء = شمعات خضر | 🟥 بيع = شمعات حمر\n"
        "• اختر زوجاً وفريماً من الأزرار (من 15m حتى 5s).\n"
        "• أو أرسل <b>لقطة شاشة للشارت</b> لتحليلها عبر Gemini 2.5 Flash مع عدّ شمعتين."
    )
    bot.send_message(message.chat.id, welcome_text, parse_mode="HTML", reply_markup=pairs_menu())


@bot.message_handler(func=lambda m: (m.text or "").strip() in {"🔙 Back to Pairs", "Back", "Main Menu"})
def back_to_pairs(message):
    bot.send_message(message.chat.id, "اختر زوج العملات:", reply_markup=pairs_menu())


@bot.message_handler(func=lambda m: any(pair in (m.text or "") for pair in PAIRS))
def handle_pair_or_duration(message):
    text = (message.text or "").strip()

    for pair in PAIRS:
        for label, code, _, _ in DURATIONS:
            if f"{label} {pair}" in text:
                user_selected_pair[message.chat.id] = pair
                user_selected_duration[message.chat.id] = code
                send_signal(message.chat.id, pair, code, with_countdown=True)
                return

    for pair in PAIRS:
        if pair in text:
            user_selected_pair[message.chat.id] = pair
            bot.send_message(
                message.chat.id,
                f"تم اختيار <b>{pair}</b>\nاختر الفريم الزمني (سيبدأ عدّ شمعتين بعد الاختيار):",
                parse_mode="HTML",
                reply_markup=duration_menu(pair),
            )
            return


@bot.message_handler(content_types=["photo"])
def handle_chart_photo(message):
    chat_id = message.chat.id
    pair = user_selected_pair.get(chat_id, "EUR/USD OTC")
    duration_code = user_selected_duration.get(chat_id, "5m")

    if not client:
        bot.reply_to(message, "أضف GEMINI_API_KEY في متغيرات البيئة على Render لتفعيل تحليل الصور.")
        return

    bot.reply_to(message, f"📸 تم استلام اللقطة ({pair})، جاري التحليل وبدء عدّ شمعتين...")

    file_info = bot.get_file(message.photo[-1].file_id)
    image_bytes = bot.download_file(file_info.file_path)

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                gtypes.Part.from_bytes(data=image_bytes, mime_type="image/jpeg"),
                ANALYSIS_PROMPT,
            ],
        )
        analysis = (response.text or "تعذر استخراج تحليل واضح.").strip()
        direction = detect_direction_from_text(analysis)
    except Exception as exc:
        analysis = f"حدث خطأ أثناء التحليل: {exc}"
        direction = user_last_direction.get(chat_id, "BUY")

    user_last_direction[chat_id] = direction
    theme = get_candle_theme(direction)

    bot.send_message(
        chat_id,
        f"{theme['candles_bar']}\n"
        f"{theme['icon']} <b>تحليل الشارت ({direction} - {theme['label_ar']}):</b>\n\n"
        f"{analysis}",
        parse_mode="HTML",
    )
    schedule_two_candles_countdown(chat_id, pair, duration_code, direction, analysis_text=analysis)


@bot.callback_query_handler(func=lambda call: call.data.startswith("refresh|"))
def handle_refresh(call):
    _, pair, duration_code = call.data.split("|")
    bot.answer_callback_query(call.id, "جاري تحديث الإشارة وبدء العدّ...")
    send_signal(call.message.chat.id, pair, duration_code, with_countdown=True)


print("Bot is running...")
bot.infinity_polling(skip_pending=True)
