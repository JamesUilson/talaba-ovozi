from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
import logging
import json
import os
import uuid
from datetime import datetime

# Logging sozlash
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Bot tokeni
BOT_TOKEN = "8591194587:AAEDif_fqWiTcyWciI9fAdjDwIcVPmpA-uU"

# Admin ID lari
ADMIN_IDS = [2110945697]

# JSON fayl nomi
DATA_FILE = "user_data.json"

# Global ma'lumotlarni saqlash
user_data_storage = {}
admin_reply_mode = {}  # {admin_id: message_id}

# Kategoriyalar va sub-kategoriyalar
CATEGORIES = {
    "Rektorat": ["Baholar", "Imtihonlar", "Qarorlar"],
    "Dekanat": ["Dars jadvali", "Stipendiya", "Talabalar muammosi"],
    "Talaba hayoti": ["Sport", "Klub faoliyati", "Madaniyat"],
    "Akademik muammolar": ["Darslar", "Amaliyot", "Semestr"],
    "Boshqa": ["Umumiy"]
}

# --- DATA HANDLING ---

def load_data():
    """Ma'lumotlarni fayldan yuklash"""
    global user_data_storage
    try:
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                user_data_storage = json.load(f)
            user_data_storage = {int(k): v for k, v in user_data_storage.items()}
            logger.info(f"✅ Ma'lumotlar fayldan yuklandi. {len(user_data_storage)} ta foydalanuvchi")
        else:
            user_data_storage = {}
            logger.info("📁 Yangi ma'lumotlar fayli yaratildi")
    except Exception as e:
        logger.error(f"❌ Ma'lumotlarni yuklashda xatolik: {e}")
        user_data_storage = {}

def save_data():
    """Ma'lumotlarni faylga saqlash"""
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(user_data_storage, f, ensure_ascii=False, indent=2)
        logger.info(f"💾 Ma'lumotlar saqlandi. {len(user_data_storage)} ta foydalanuvchi")
    except Exception as e:
        logger.error(f"❌ Ma'lumotlarni saqlashda xatolik: {e}")

def get_current_time():
    """Joriy vaqtni olish"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# --- START ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start komandasi"""
    user_id = update.effective_user.id
    username = update.effective_user.username or "Mavjud emas"
    first_name = update.effective_user.first_name or "Foydalanuvchi"

    if user_id in ADMIN_IDS:
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("📊 Statistika", callback_data="admin_stats")],
            [InlineKeyboardButton("👥 Barcha foydalanuvchilar", callback_data="admin_users")],
            [InlineKeyboardButton("🆘 Yordam", callback_data="admin_help")]  # ✅ SOS tugmasi
        ])
        await update.message.reply_text(
            "👋 Admin paneliga xush kelibsiz! Quyidagi imkoniyatlardan foydalaning:",
            reply_markup=keyboard
        )
        return

    # Oddiy foydalanuvchilar uchun
    if user_id not in user_data_storage:
        user_data_storage[user_id] = {
            "messages": [],
            "replies": [],
            "username": username,
            "first_name": first_name,
            "registered_at": get_current_time()
        }
        save_data()

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(cat, callback_data=f"category_{cat}")] 
        for cat in CATEGORIES.keys()
    ])
    
    await update.message.reply_text(
        "Assalomu alaykum! Talaba Support 24/7 dasturiga xush kelibsiz.\n\n"
        "Savol, shikoyat yoki taklif yuborish uchun kategoriyani tanlang:",
        reply_markup=keyboard
    )

# --- CATEGORY SELECTION ---

async def category_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Kategoriya tanlash"""
    query = update.callback_query
    await query.answer()
    
    category = query.data.split("_", 1)[1]
    
    # Subcategory tugmalari
    subcats = CATEGORIES.get(category, ["Umumiy"])
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(sub, callback_data=f"subcat_{category}|{sub}")] 
        for sub in subcats
    ])
    
    await query.edit_message_text(
        f"📂 Siz '{category}' kategoriyasini tanladingiz.\nIltimos, sub-kategoriyani tanlang:",
        reply_markup=keyboard
    )

# --- SUBCATEGORY SELECTION ---

async def subcategory_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Sub-kategoriya tanlash"""
    query = update.callback_query
    await query.answer()
    
    data = query.data.split("_", 1)[1]
    category, sub_category = data.split("|")

    # Anonimlik tanlash
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Anonim", callback_data=f"anon_{category}|{sub_category}|True")],
        [InlineKeyboardButton("ℹ️ Ism bilan", callback_data=f"anon_{category}|{sub_category}|False")]
    ])
    
    await query.edit_message_text(
        "🔒 Siz xabarni anonim yubormoqchimisiz yoki ism bilan?",
        reply_markup=keyboard
    )

# --- ANONIMITY HANDLER ---

async def anonymity_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Anonimlik tanlash"""
    query = update.callback_query
    await query.answer()
    
    category, sub_category, anon_flag = query.data.split("_", 1)[1].split("|")
    is_anonymous = anon_flag == "True"

    # Keyingi bosqich: xabar yozish
    context.user_data["pending_message"] = {
        "category": category,
        "sub_category": sub_category,
        "anonymous": is_anonymous
    }
    
    await query.edit_message_text(
        f"✏️ Iltimos, xabaringizni yozing:\n\n"
        f"📂 Kategoriya: {category}\n"
        f"📑 Sub-kategoriya: {sub_category}\n"
        f"🔒 Holat: {'Anonim' if is_anonymous else 'Ism bilan'}"
    )

# --- HANDLE USER MESSAGE ---

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Foydalanuvchi xabarlarini qayta ishlash"""
    user_id = update.effective_user.id
    text = update.message.text.strip()

    # Admin javobi rejimida bo'lsa
    if user_id in ADMIN_IDS and user_id in admin_reply_mode:
        await handle_admin_reply(update, context)
        return

    if user_id in ADMIN_IDS:
        await update.message.reply_text("ℹ️ Admin rejimi. Foydalanuvchi xabarlarini kutmoqdasiz.")
        return

    # Agar foydalanuvchi hali pending_message ni tanlamagan bo'lsa
    if "pending_message" not in context.user_data:
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("📝 Kategoriya tanlash", callback_data="start_categories")]
        ])
        await update.message.reply_text(
            "❌ Iltimos, avval kategoriya tanlang:",
            reply_markup=keyboard
        )
        return

    # Xabar uzunligini tekshirish
    if len(text) < 5:
        await update.message.reply_text("❌ Xabar juda qisqa. Iltimos, batafsilroq yozing.")
        return

    if len(text) > 2000:
        await update.message.reply_text("❌ Xabar juda uzun. Iltimos, qisqaroq yozing (2000 belgidan kam).")
        return

    pending = context.user_data["pending_message"]
    msg_id = str(uuid.uuid4())[:8]

    user_entry = {
        "id": msg_id,
        "text": text,
        "category": pending["category"],
        "sub_category": pending["sub_category"],
        "status": "Yangi",
        "anonymous": pending["anonymous"],
        "timestamp": get_current_time()
    }

    # Ma'lumotlarni saqlash
    if user_id not in user_data_storage:
        user_data_storage[user_id] = {
            "messages": [user_entry],
            "replies": [],
            "username": update.effective_user.username or "Mavjud emas",
            "first_name": update.effective_user.first_name or "Foydalanuvchi",
            "registered_at": get_current_time()
        }
    else:
        user_data_storage[user_id]["messages"].append(user_entry)

    save_data()
    del context.user_data["pending_message"]

    # Adminlarga yuborish
    await send_to_admins(context, user_id, user_entry)
    
    await update.message.reply_text(
        "✅ Xabaringiz qabul qilindi! Tez orada adminlarimiz javob berishadi.\n\n"
        "Yana xabar yuborish uchun /start ni bosing."
    )

# --- SEND TO ADMINS ---

async def send_to_admins(context, user_id, message_entry):
    """Xabarni barcha adminlarga yuborish"""
    user_data = user_data_storage[user_id]
    
    if message_entry["anonymous"]:
        # Anonim holatda
        display_name = "Anonim"
        username_display = "Anonim"
        user_id_display = "Anonim"
    else:
        # Ism bilan holatda
        display_name = user_data["first_name"]
        username_display = f"@{user_data['username']}" if user_data['username'] else "Yo'q"
        user_id_display = user_id

    admin_keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📝 Javob berish", callback_data=f"reply_{user_id}_{message_entry['id']}"),
            InlineKeyboardButton("📋 Tarix", callback_data=f"history_{user_id}")
        ],
        [
            InlineKeyboardButton("✅ Yopish", callback_data=f"close_{user_id}_{message_entry['id']}")
        ]
    ])

    message_text = f"""📩 YANGI XABAR

👤 Foydalanuvchi: {display_name}
📱 Username: {username_display}
🆔 User ID: {user_id_display}
📂 Kategoriya: {message_entry['category']}
📑 Sub-kategoriya: {message_entry['sub_category']}
⏰ Vaqt: {message_entry['timestamp']}
🆔 Xabar ID: {message_entry['id']}

❓ Xabar:
{message_entry['text']}"""

    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(
                chat_id=admin_id,
                text=message_text,
                reply_markup=admin_keyboard
            )
        except Exception as e:
            logger.error(f"❌ Admin {admin_id} ga yuborishda xatolik: {e}")
            
# --- CALLBACK HANDLER ---

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Barcha callback querylarni boshqarish"""
    query = update.callback_query
    data = query.data
    
    try:
        await query.answer()
        
        if data.startswith("category_"):
            await category_handler(update, context)
        elif data.startswith("subcat_"):
            await subcategory_handler(update, context)
        elif data.startswith("anon_"):
            await anonymity_handler(update, context)
        elif data.startswith("reply_"):
            parts = data.split("_")
            await start_reply(query, context, parts[1], parts[2])  # user_id, message_id
        elif data.startswith("history_"):
            await show_history(query, context, data.split("_")[1])
        elif data.startswith("close_"):
            parts = data.split("_")
            await close_ticket(query, context, parts[1], parts[2])  # user_id, message_id
        elif data == "start_categories":
            await show_categories(query, context)
        elif data == "admin_stats":
            await show_admin_stats(query, context)
        elif data == "admin_users":
            await show_all_users(query, context)
        elif data.startswith("back_"):
            await back_to_main(query, context)
            
    except Exception as e:
        logger.error(f"Callback handler xatosi: {e}")
        await query.edit_message_text("❌ Xatolik yuz berdi. Iltimos, qaytadan urinib ko'ring.")

async def show_categories(query, context):
    """Kategoriyalarni ko'rsatish"""
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(cat, callback_data=f"category_{cat}")] 
        for cat in CATEGORIES.keys()
    ])
    
    await query.edit_message_text(
        "Savol, shikoyat yoki taklif yuborish uchun kategoriyani tanlang:",
        reply_markup=keyboard
    )

# --- ADMIN REPLY HANDLER ---

async def start_reply(query, context, user_id, message_id):
    """Admin javob yozish rejimini boshlash"""
    admin_id = query.from_user.id
    admin_reply_mode[admin_id] = {"user_id": user_id, "message_id": message_id}
    
    await query.edit_message_text(
        f"✏️ Javob yozish rejimi:\n"
        f"👤 Foydalanuvchi: {user_id}\n"
        f"🆔 Xabar ID: {message_id}\n\n"
        f"Iltimos, javobingizni yuboring yoki /cancel ni bosing:"
    )

async def handle_admin_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin javobini qayta ishlash"""
    admin_id = update.effective_user.id
    
    if admin_id not in admin_reply_mode:
        return
        
    reply_data = admin_reply_mode[admin_id]
    user_id = int(reply_data["user_id"])
    message_id = reply_data["message_id"]
    reply_text = update.message.text.strip()

    # Xabarni topish va yangilash
    target_user_id = None
    for uid, udata in user_data_storage.items():
        for msg in udata["messages"]:
            if msg["id"] == message_id and uid == user_id:
                target_user_id = uid
                msg["status"] = "Javob berildi"
                udata["replies"].append({
                    "admin_id": admin_id,
                    "text": reply_text,
                    "timestamp": get_current_time(),
                    "original_message_id": message_id
                })
                save_data()
                break
        if target_user_id:
            break

    if not target_user_id:
        await update.message.reply_text("❌ Xabar topilmadi.")
        del admin_reply_mode[admin_id]
        return

    # Foydalanuvchiga javob yuborish
    user_data = user_data_storage[target_user_id]
    display_text = f"""📨 ADMIN JAVOBI

Sizning xabaringizga javob:
{reply_text}

ℹ️ Agar yana savollaringiz bo'lsa, /start ni bosing."""

    try:
        await context.bot.send_message(chat_id=target_user_id, text=display_text)
        await update.message.reply_text("✅ Javob foydalanuvchiga muvaffaqiyatli yuborildi!")
        
        # Xabar statusini yangilash
        for msg in user_data["messages"]:
            if msg["id"] == message_id:
                msg["status"] = "Javob berildi"
                break
        save_data()
        
    except Exception as e:
        await update.message.reply_text(f"❌ Foydalanuvchiga yuborishda xatolik: {e}")

    del admin_reply_mode[admin_id]

# --- SHOW HISTORY ---

async def show_history(query, context, user_id_str):
    """Foydalanuvchi tarixini ko'rsatish"""
    try:
        user_id = int(user_id_str)
    except ValueError:
        await query.edit_message_text("❌ Noto'g'ri foydalanuvchi IDsi.")
        return

    if user_id not in user_data_storage:
        await query.edit_message_text("❌ Foydalanuvchi ma'lumotlari topilmadi.")
        return

    udata = user_data_storage[user_id]
    
    text = f"""📋 FOYDALANUVCHI TARIXI

👤 Ism: {udata['first_name']}
📱 Username: @{udata['username']}
🆔 ID: {user_id}
📅 Ro'yxatdan o'tgan: {udata.get('registered_at', "Noma'lum")}

📨 XABARLAR ({len(udata['messages'])} ta):
"""

    for i, msg in enumerate(udata["messages"], 1):
        anon_text = " (Anonim)" if msg["anonymous"] else ""
        status_icon = "✅" if msg["status"] == "Javob berildi" else "🕒" if msg["status"] == "Yangi" else "❌"
        text += f"{i}. {status_icon} [{msg['category']}/{msg['sub_category']}] {msg['text'][:50]}...{anon_text} | {msg['status']}\n"

    text += f"\n📩 ADMIN JAVOBLARI ({len(udata['replies'])} ta):\n"
    if udata["replies"]:
        for i, reply in enumerate(udata["replies"], 1):
            text += f"{i}. 📝 {reply['text'][:50]}... | {reply['timestamp']}\n"
    else:
        text += "Hozircha javob yo'q"

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Orqaga", callback_data="back_admin")]
    ])
    
    await query.edit_message_text(text, reply_markup=keyboard)

# --- CLOSE TICKET ---

async def close_ticket(query, context, user_id_str, message_id):
    """Ticketni yopish"""
    try:
        user_id = int(user_id_str)
    except ValueError:
        await query.edit_message_text("❌ Noto'g'ri foydalanuvchi IDsi.")
        return

    target_user_id = None
    for uid, udata in user_data_storage.items():
        for msg in udata["messages"]:
            if msg["id"] == message_id and uid == user_id:
                target_user_id = uid
                msg["status"] = "Yopilgan"
                save_data()
                break
        if target_user_id:
            break

    if target_user_id:
        try:
            await context.bot.send_message(
                chat_id=target_user_id, 
                text="ℹ️ Sizning so'rovingiz yopildi. Agar yana savollaringiz bo'lsa, /start ni bosing."
            )
            await query.edit_message_text("✅ Ticket muvaffaqiyatli yopildi.")
        except Exception as e:
            await query.edit_message_text(f"✅ Ticket yopildi, lekin foydalanuvchiga xabar yuborilmadi: {e}")
    else:
        await query.edit_message_text("❌ Xabar topilmadi.")

# --- ADMIN STATISTICS ---

async def show_admin_stats(query, context):
    """Admin statistikasini ko'rsatish - yangilangan versiya"""
    total_users = len(user_data_storage)
    total_messages = sum(len(udata["messages"]) for udata in user_data_storage.values())
    total_replies = sum(len(udata["replies"]) for udata in user_data_storage.values())
    
    # Status bo'yicha statistika
    status_stats = {}
    category_stats = {}
    today_messages = 0
    today_date = datetime.now().strftime("%Y-%m-%d")
    
    for udata in user_data_storage.values():
        for msg in udata["messages"]:
            status = msg["status"]
            status_stats[status] = status_stats.get(status, 0) + 1
            
            # Kategoriya statistikasi
            category = msg["category"]
            category_stats[category] = category_stats.get(category, 0) + 1
            
            # Bugungi xabarlar
            if msg.get('timestamp', '').startswith(today_date):
                today_messages += 1

    # Vaqt qo'shamiz, har doim yangilanganligini ko'rsatish uchun
    current_time = datetime.now().strftime("%H:%M:%S")
    
    stats_text = f"""📊 BOT STATISTIKASI
⏰ Yangilangan: {current_time}

👥 Jami foydalanuvchilar: {total_users}
📨 Jami xabarlar: {total_messages}
📩 Jami javoblar: {total_replies}
📊 Bugungi xabarlar: {today_messages}

📈 XABAR HOLATLARI:"""
    
    for status, count in status_stats.items():
        stats_text += f"\n• {status}: {count} ta"

    stats_text += "\n\n📂 KATEGORIYALAR BO'YICHA:"
    for category, count in category_stats.items():
        stats_text += f"\n• {category}: {count} ta"

    # Eng faol 5 ta foydalanuvchi
    active_users = []
    for user_id, udata in user_data_storage.items():
        msg_count = len(udata["messages"])
        if msg_count > 0:
            active_users.append((udata['first_name'], msg_count))
    
    active_users.sort(key=lambda x: x[1], reverse=True)
    
    stats_text += "\n\n🏆 ENG FAOL FOYDALANUVCHILAR:"
    for i, (name, count) in enumerate(active_users[:5], 1):
        stats_text += f"\n{i}. {name}: {count} xabar"

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Yangilash", callback_data="admin_stats")],
        [InlineKeyboardButton("👥 Barcha foydalanuvchilar", callback_data="admin_users")],
        [InlineKeyboardButton("🔙 Orqaga", callback_data="back_admin")]
    ])
    
    try:
        await query.edit_message_text(stats_text, reply_markup=keyboard)
    except Exception as e:
        if "Message is not modified" in str(e):
            # Agar xabar o'zgarmagan bo'lsa, faqat bildirish
            await query.answer("✅ Statistikalar yangilandi!")
        else:
            logger.error(f"Stats yangilashda xatolik: {e}")
            await query.answer("❌ Yangilashda xatolik!")

async def show_all_users(query, context):
    """Barcha foydalanuvchilar ro'yxati - yangilangan versiya"""
    if not user_data_storage:
        await query.edit_message_text("❌ Hozircha foydalanuvchilar yo'q.")
        return

    # Foydalanuvchilarni xabarlar soni bo'yicha tartiblash
    sorted_users = sorted(
        user_data_storage.items(),
        key=lambda x: len(x[1]["messages"]),
        reverse=True
    )

    text = "👥 BARCHA FOYDALANUVCHILAR\n\n"
    
    for i, (user_id, udata) in enumerate(sorted_users, 1):
        msg_count = len(udata["messages"])
        reply_count = len(udata["replies"])
        username = f"@{udata['username']}" if udata['username'] else "Yo'q"
        status = "✅ Faol" if msg_count > 0 else "💤 NoFaol"
        
        text += f"{i}. {udata['first_name']} ({username})\n"
        text += f"   🆔: {user_id} | {status}\n"
        text += f"   📨: {msg_count} xabar | 📩: {reply_count} javob\n"
        
        if i < len(sorted_users):  # Oxirgi foydalanuvchidan keyin bo'sh joy qo'shmaslik
            text += "\n"

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("📊 Statistika", callback_data="admin_stats")],
        [InlineKeyboardButton("🔙 Orqaga", callback_data="back_admin")]
    ])
    
    try:
        await query.edit_message_text(text, reply_markup=keyboard)
    except Exception as e:
        if "Message is not modified" in str(e):
            await query.answer("✅ Ro'yxat yangilandi!")
        else:
            logger.error(f"Users ro'yxatida xatolik: {e}")

async def back_to_main(query, context):
    """Asosiy menyuga qaytish - yangilangan versiya"""
    user_id = query.from_user.id
    
    if user_id in ADMIN_IDS:
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("📊 Statistika", callback_data="admin_stats")],
            [InlineKeyboardButton("👥 Barcha foydalanuvchilar", callback_data="admin_users")],
            [InlineKeyboardButton("🆘 Yordam", callback_data="admin_help")]
        ])
        
        admin_text = """👋 ADMIN PANELI

Quyidagi imkoniyatlardan foydalaning:

• 📊 Statistika - Bot faolligi
• 👥 Foydalanuvchilar - Barcha userlar
• 🆘 Yordam - Admin qo'llanmasi"""

        try:
            await query.edit_message_text(admin_text, reply_markup=keyboard)
        except Exception as e:
            if "Message is not modified" not in str(e):
                logger.error(f"Back to main xatosi: {e}")
    else:
        await show_categories(query, context)

# Yangi funksiya: Admin yordami
async def show_admin_help(query, context):
    """Admin uchun yordam menyusi"""
    help_text = """🆘 ADMIN QO'LLANMASI

📝 JAVOB BERISH:
1. Foydalanuvchi xabariga "Javob berish" tugmasini bosing
2. Xabaringizni yozing
3. Javob avtomatik yuboriladi

📋 TARIXNI KO'RISH:
• "Tarix" tugmasi - foydalanuvchi barcha xabarlari

✅ TICKET YOPISH:
• "Yopish" tugmasi - so'rovni yopadi

📊 STATISTIKA:
• Foydalanuvchilar, xabarlar, javoblar
• Kategoriyalar bo'yicha taqsimot
• Eng faol foydalanuvchilar

🔙 ORQAGA:
• Har bir sahifadan asosiy menyuga qaytish"""

    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔙 Orqaga", callback_data="back_admin")]
    ])
    
    await query.edit_message_text(help_text, reply_markup=keyboard)

# Button handler ga yangi funksiya qo'shish
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Barcha callback querylarni boshqarish"""
    query = update.callback_query
    
    try:
        await query.answer()
        
        if query.data.startswith("category_"):
            await category_handler(update, context)
        elif query.data.startswith("subcat_"):
            await subcategory_handler(update, context)
        elif query.data.startswith("anon_"):
            await anonymity_handler(update, context)
        elif query.data.startswith("reply_"):
            parts = query.data.split("_")
            await start_reply(query, context, parts[1], parts[2])
        elif query.data.startswith("history_"):
            await show_history(query, context, query.data.split("_")[1])
        elif query.data.startswith("close_"):
            parts = query.data.split("_")
            await close_ticket(query, context, parts[1], parts[2])
        elif query.data == "start_categories":
            await show_categories(query, context)
        elif query.data == "admin_stats":
            await show_admin_stats(query, context)
        elif query.data == "admin_users":
            await show_all_users(query, context)
        elif query.data == "admin_help":
            await show_admin_help(query, context)
        elif query.data == "back_admin":
            await back_to_main(query, context)
            
    except Exception as e:
        logger.error(f"Callback handler xatosi: {e}")
        # Xatoni foydalanuvchiga ko'rsatmaslik
        try:
            await query.answer("❌ Xatolik yuz berdi!")
        except:
            pass

# --- CANCEL COMMAND ---

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Joriy amalni bekor qilish"""
    user_id = update.effective_user.id
    
    if user_id in admin_reply_mode:
        del admin_reply_mode[user_id]
        await update.message.reply_text("❌ Javob berish bekor qilindi.")
        return
    
    if "pending_message" in context.user_data:
        del context.user_data["pending_message"]
        await update.message.reply_text("❌ Xabar yuborish bekor qilindi.")
        return
    
    await update.message.reply_text("ℹ️ Hech nima bekor qilinmadi.")

# --- ERROR HANDLER ---

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Xatolarni qayta ishlash"""
    logger.error(f"Xatolik: {context.error}", exc_info=context.error)
    
    if update and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "❌ Kutilmagan xatolik yuz berdi. Iltimos, qaytadan urinib ko'ring."
            )
        except:
            pass

# --- MAIN ---

def main():
    """Asosiy dastur"""
    load_data()
    
    application = Application.builder().token(BOT_TOKEN).build()

    # Handlerlar
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("cancel", cancel))
    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.add_error_handler(error_handler)

    print("🚀 Bot ishga tushdi...")
    print(f"📊 {len(user_data_storage)} ta foydalanuvchi yuklandi")
    print(f"👮 {len(ADMIN_IDS)} ta admin mavjud")
    
    application.run_polling()

if __name__ == "__main__":
    main()