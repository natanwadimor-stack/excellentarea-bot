import os, sqlite3, asyncio
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters

TOKEN = os.getenv("TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "9137351243"))
CHANNEL = "@excellentareainpo"
WEBSITE = "https://excellentarea.vercel.app"
PER_PAGE = 5
AUTO_DELETE_DELAY = 10

DB_PATH = os.getenv("DATABASE_PATH", "/data/uc.db")
os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
cur = conn.cursor()
cur.execute("CREATE TABLE IF NOT EXISTS links (id INTEGER PRIMARY KEY AUTOINCREMENT, link TEXT, title TEXT)")
conn.commit()

INITIAL_LINKS = [
    ("https://uc-share.com/s/7612c7c7c54f4?la=id", "Asupan 1"),
    ("https://uc-share.com/s/0a8b9b92e3534?la=id", "Asupan 2"),
    ("https://uc-share.com/s/3921cc2794634?la=id", "Asupan 3"),
    ("https://uc-share.com/s/619f19d5fe5d4?la=id", "Asupan 4"),
    ("https://uc-share.com/s/79d7451b7b864?la=id", "Asupan 5"),
    ("https://uc-share.com/s/b40a433c37684?la=id", "Asupan 6"),
    ("https://uc-share.com/s/8415890dc3354?la=id", "Asupan 7"),
    ("https://uc-share.com/s/cb97fc9e33e34?la=id", "Asupan 8"),
    ("https://uc-share.com/s/9e8a99fe31cb4?la=id", "Asupan 9"),
    ("https://uc-share.com/s/faa0edbd3b2f4?la=id", "Asupan 10"),
]

cur.execute("SELECT COUNT(*) FROM links")
if cur.fetchone()[0] == 0:
    cur.executemany("INSERT INTO links (link, title) VALUES (?, ?)", INITIAL_LINKS)
    conn.commit()
    print("10 link awal berhasil dimasukkan.")

def is_admin(user_id):
    return user_id == ADMIN_ID

async def auto_delete(message, delay=AUTO_DELETE_DELAY):
    await asyncio.sleep(delay)
    try:
        await message.delete()
    except:
        pass

def schedule_delete(message, delay=AUTO_DELETE_DELAY):
    asyncio.create_task(auto_delete(message, delay))

def get_page(page):
    offset = (page - 1) * PER_PAGE
    cur.execute("SELECT id, link, title FROM links ORDER BY id ASC LIMIT ? OFFSET ?", (PER_PAGE, offset))
    return cur.fetchall()

def total_pages():
    cur.execute("SELECT COUNT(*) FROM links")
    total = cur.fetchone()[0]
    return (total + PER_PAGE - 1) // PER_PAGE or 1

def make_keyboard(page, admin=False):
    rows = []
    for id_, link, title in get_page(page):
        txt = title if title else link[:40] + "..."
        if admin:
            rows.append([
                InlineKeyboardButton(f"🔗 {txt}", url=link),
                InlineKeyboardButton("🗑️ Hapus", callback_data=f"del_{id_}_{page}")
            ])
        else:
            rows.append([InlineKeyboardButton(f"🔗 {txt}", url=link)])
    nav = []
    if page > 1:
        nav.append(InlineKeyboardButton("⬅️ Sebelumnya", callback_data=f"page_{page-1}"))
    nav.append(InlineKeyboardButton(f"Halaman {page} dari {total_pages()}", callback_data="noop"))
    if page < total_pages():
        nav.append(InlineKeyboardButton("Berikutnya ➡️", callback_data=f"page_{page+1}"))
    rows.append(nav)
    rows.append([InlineKeyboardButton("🌐 Kunjungi Website", url=WEBSITE)])
    return InlineKeyboardMarkup(rows)

async def is_joined(user_id, context):
    try:
        member = await context.bot.get_chat_member(chat_id=CHANNEL, user_id=user_id)
        return member.status in ["member", "administrator", "creator"]
    except Exception as e:
        print(f"Gagal memeriksa status keanggotaan: {e}")
        return False

async def force_join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await is_joined(update.effective_user.id, context):
        return True
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("✅ Bergabung ke Channel", url="https://t.me/excellentareainpo")]])
    msg_text = "Anda harus bergabung ke channel terlebih dahulu untuk menggunakan bot ini.\n\nSilakan klik tombol di bawah untuk bergabung, kemudian coba lagi."
    if update.callback_query:
        await update.callback_query.answer("Anda belum bergabung ke channel.", show_alert=True)
        m = await update.callback_query.message.reply_text(msg_text, reply_markup=kb)
        schedule_delete(m)
    else:
        m = await update.message.reply_text(msg_text, reply_markup=kb)
        schedule_delete(update.message, 3)
        schedule_delete(m)
    return False

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await force_join(update, context):
        return
    schedule_delete(update.message, 3)
    kb_inline = InlineKeyboardMarkup([
        [InlineKeyboardButton("🌐 Kunjungi Website", url=WEBSITE)],
        [InlineKeyboardButton("📂 Lihat Daftar Link", callback_data="page_1")]
    ])
    kb_bawah = ReplyKeyboardMarkup([
        [KeyboardButton("📂 Daftar Link"), KeyboardButton("🌐 Website")],
        [KeyboardButton("➕ Tambah Link"), KeyboardButton("❓ Bantuan")]
    ], resize_keyboard=True, one_time_keyboard=False)
    m = await update.message.reply_text(
        "Selamat datang.\n\nSilakan pilih menu di bawah ini:",
        reply_markup=kb_inline
    )
    await update.message.reply_text("Pilih menu:", reply_markup=kb_bawah)
    schedule_delete(m)

async def website_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await force_join(update, context):
        return
    schedule_delete(update.message, 3)
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("🌐 Buka Website", url=WEBSITE)]])
    m = await update.message.reply_text("Silakan kunjungi website resmi kami:", reply_markup=kb)
    schedule_delete(m)

async def add_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await force_join(update, context):
        return
    schedule_delete(update.message, 3)
    if not is_admin(update.effective_user.id):
        m = await update.message.reply_text("Maaf, hanya owner yang bisa menambah link.")
        schedule_delete(m)
        return
    if not context.args:
        m = await update.message.reply_text("Format tidak valid.\n\nContoh: /add https://contoh.com")
        schedule_delete(m)
        return
    link = context.args[0]
    if len(context.args) > 1:
        title = " ".join(context.args[1:])
    else:
        cur.execute("SELECT COUNT(*) FROM links")
        total = cur.fetchone()[0]
        title = f"Asupan {total + 1}"
    cur.execute("INSERT INTO links (link, title) VALUES (?, ?)", (link, title))
    conn.commit()
    m = await update.message.reply_text(f"Link berhasil disimpan.\n\n{title}\n{link}")
    schedule_delete(m)

async def list_links(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await force_join(update, context):
        return
    schedule_delete(update.message, 3)
    page = 1
    if context.args:
        try:
            page = int(context.args[0])
        except ValueError:
            page = 1
    if not get_page(page):
        m = await update.message.reply_text("Belum ada link yang tersimpan.")
        schedule_delete(m)
        return
    admin = is_admin(update.effective_user.id)
    m = await update.message.reply_text("Daftar Link Tersimpan:", reply_markup=make_keyboard(page, admin))
    schedule_delete(m, 30)

async def handle_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await force_join(update, context):
        return
    text = update.message.text
    schedule_delete(update.message, 3)

    if text == "📂 Daftar Link":
        if not get_page(1):
            m = await update.message.reply_text("Belum ada link yang tersimpan.")
            schedule_delete(m)
            return
        admin = is_admin(update.effective_user.id)
        m = await update.message.reply_text("Daftar Link Tersimpan:", reply_markup=make_keyboard(1, admin))
        schedule_delete(m, 30)

    elif text == "🌐 Website":
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("🌐 Buka Website", url=WEBSITE)]])
        m = await update.message.reply_text("Silakan kunjungi website resmi kami:", reply_markup=kb)
        schedule_delete(m)

    elif text == "➕ Tambah Link":
        if not is_admin(update.effective_user.id):
            m = await update.message.reply_text("Maaf, hanya owner yang bisa menambah link.")
            schedule_delete(m)
            return
        m = await update.message.reply_text("Untuk menambah link, kirim perintah:\n\n/add <link> [judul]\n\nContoh: /add https://contoh.com\n\nJika judul tidak diisi, bot akan otomatis memberi judul Asupan 1, Asupan 2, dan seterusnya.")
        schedule_delete(m)

    elif text == "❓ Bantuan":
        m = await update.message.reply_text("Bantuan:\n\n• 📂 Daftar Link - Melihat semua link\n• 🌐 Website - Membuka website\n• ➕ Tambah Link - Menambah link baru (khusus owner)")
        schedule_delete(m)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    if data.startswith("page_"):
        if not await force_join(update, context):
            return
        page = int(data.split("_")[1])
        admin = is_admin(update.effective_user.id)
        await query.edit_message_text("Daftar Link Tersimpan:", reply_markup=make_keyboard(page, admin))
        schedule_delete(query.message, 30)
    elif data.startswith("del_"):
        if not await force_join(update, context):
            return
        if not is_admin(update.effective_user.id):
            await query.answer("Maaf, hanya owner yang bisa menghapus link.", show_alert=True)
            return
        _, link_id, page = data.split("_")
        cur.execute("DELETE FROM links WHERE id=?", (link_id,))
        conn.commit()
        await query.answer("Link berhasil dihapus.", show_alert=True)
        current_page = int(page)
        if not get_page(current_page) and current_page > 1:
            current_page -= 1
        if not get_page(current_page):
            await query.edit_message_text("Belum ada link yang tersimpan.")
        else:
            admin = is_admin(update.effective_user.id)
            await query.edit_message_text("Daftar Link Tersimpan:", reply_markup=make_keyboard(current_page, admin))
        schedule_delete(query.message, 30)

async def del_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await force_join(update, context):
        return
    schedule_delete(update.message, 3)
    if not is_admin(update.effective_user.id):
        m = await update.message.reply_text("Maaf, hanya owner yang bisa menghapus link.")
        schedule_delete(m)
        return
    if not context.args:
        m = await update.message.reply_text("Format tidak valid.\n\nContoh: /del 12")
        schedule_delete(m)
        return
    cur.execute("DELETE FROM links WHERE id=?", (context.args[0],))
    conn.commit()
    m = await update.message.reply_text("Link berhasil dihapus.")
    schedule_delete(m)

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("add", add_link))
    app.add_handler(CommandHandler("list", list_links))
    app.add_handler(CommandHandler("del", del_link))
    app.add_handler(CommandHandler("website", website_cmd))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_button))
    print("Bot berjalan...")
    app.run_polling()

if __name__ == "__main__":
    main()
