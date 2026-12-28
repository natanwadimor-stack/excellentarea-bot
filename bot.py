import os, sqlite3, asyncio
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

TOKEN = os.getenv("TOKEN")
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
    cur.execute("SELECT id, link, title FROM links ORDER BY id DESC LIMIT ? OFFSET ?", (PER_PAGE, offset))
    return cur.fetchall()

def total_pages():
    cur.execute("SELECT COUNT(*) FROM links")
    total = cur.fetchone()[0]
    return (total + PER_PAGE - 1) // PER_PAGE or 1

def make_keyboard(page):
    rows = []
    for id_, link, title in get_page(page):
        txt = title if title else link[:40] + "..."
        rows.append([
            InlineKeyboardButton(f"🔗 {txt}", url=link),
            InlineKeyboardButton("🗑️ Hapus", callback_data=f"del_{id_}_{page}")
        ])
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
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🌐 Kunjungi Website", url=WEBSITE)],
        [InlineKeyboardButton("📂 Lihat Daftar Link", callback_data="page_1")]
    ])
    m = await update.message.reply_text(
        "Selamat datang.\n\n"
        "Gunakan perintah berikut:\n"
        "/add <link> [judul] - Menyimpan link baru\n"
        "/list [halaman] - Melihat daftar link\n"
        "/website - Membuka website resmi\n"
        "/del <id> - Menghapus link berdasarkan ID",
        reply_markup=kb
    )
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
    if not context.args:
        m = await update.message.reply_text("Format tidak valid.\n\nContoh: /add https://contoh.com Judul Link")
        schedule_delete(m)
        return
    link = context.args[0]
    title = " ".join(context.args[1:]) if len(context.args) > 1 else link
    cur.execute("INSERT INTO links (link, title) VALUES (?, ?)", (link, title))
    conn.commit()
    m = await update.message.reply_text(f"Link berhasil disimpan.\n\n{link}")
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
    m = await update.message.reply_text("Daftar Link Tersimpan:", reply_markup=make_keyboard(page))
    schedule_delete(m, 30)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    if data.startswith("page_"):
        if not await force_join(update, context):
            return
        page = int(data.split("_")[1])
        await query.edit_message_text("Daftar Link Tersimpan:", reply_markup=make_keyboard(page))
        schedule_delete(query.message, 30)
    elif data.startswith("del_"):
        if not await force_join(update, context):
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
            await query.edit_message_text("Daftar Link Tersimpan:", reply_markup=make_keyboard(current_page))
        schedule_delete(query.message, 30)

async def del_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await force_join(update, context):
        return
    schedule_delete(update.message, 3)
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
    print("Bot berjalan...")
    app.run_polling()

if __name__ == "__main__":
    main()
