import os, sqlite3, asyncio, httpx
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, ReplyKeyboardMarkup, KeyboardButton, LabeledPrice
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters, PreCheckoutQueryHandler

TOKEN = os.getenv("TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "9137351243"))
CHANNEL = "@excellentareainpo"
GROUP_LINK = "https://t.me/+76uIFXo8-lNiZmJl"
GROUP_ID = os.getenv("GROUP_ID", "-1005773118812")
WEBSITE = "https://excellentarea.vercel.app"
OWNER_URL = "https://t.me/natanexc"
PER_PAGE = 5
AUTO_DELETE_DELAY = 10
PREMIUM_PRICE = 1
WA_API_URL = os.getenv("WA_API_URL", "http://localhost:3000").rstrip("/")
WA_API_KEY = os.getenv("WA_API_KEY", "excellentarea123")
WAITING_JADIBOTWA = set()

DB_PATH = os.getenv("DATABASE_PATH", "/data/uc.db")
os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
cur = conn.cursor()

cur.execute("CREATE TABLE IF NOT EXISTS links (id INTEGER PRIMARY KEY AUTOINCREMENT, link TEXT, title TEXT)")
cur.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT, first_seen TEXT, last_seen TEXT, start_count INTEGER DEFAULT 0)")
cur.execute("CREATE TABLE IF NOT EXISTS premium (user_id INTEGER PRIMARY KEY, username TEXT, bought_at TEXT)")
cur.execute("CREATE TABLE IF NOT EXISTS ads (id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT, url TEXT)")
cur.execute("CREATE TABLE IF NOT EXISTS jpm_log (user_id INTEGER, tanggal TEXT, jumlah INTEGER DEFAULT 0, PRIMARY KEY(user_id, tanggal))")
cur.execute("CREATE TABLE IF NOT EXISTS welcome_cfg (id INTEGER PRIMARY KEY, welcome TEXT, goodbye TEXT)")
cur.execute("CREATE TABLE IF NOT EXISTS promote_cfg (id INTEGER PRIMARY KEY, teks TEXT, aktif INTEGER DEFAULT 1)")
cur.execute("CREATE TABLE IF NOT EXISTS tg_welcome_cfg (id INTEGER PRIMARY KEY, teks TEXT, aktif INTEGER DEFAULT 1)")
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
    ("https://uc-share.com/s/17f4448af9424?la=id", "Asupan 11"),
    ("https://uc-share.com/s/86c5ac306c564?la=id", "Asupan 12"),
    ("https://uc-share.com/s/7e4c7b272fe34?la=id", "Asupan 13"),
    ("https://uc-share.com/s/d0d2da505c4f4?la=id", "Asupan 14"),
    ("https://uc-share.com/s/1507630c25cc4?la=id", "Asupan 15"),
    ("https://uc-share.com/s/20b5979aa7254?la=id", "Asupan 16"),
    ("https://uc-share.com/s/86c5ac306c564?la=id", "Asupan 16"),
    ("https://uc-share.com/s/17f4448af9424?la=id", "Asupan 17"),
    ("https://uc-share.com/s/86c5ac306c564?la=id", "Asupan 18"),
    ("https://uc-share.com/s/aa6b8acb2a0e4?la=id", "Asupan 19"),
    ("https://uc-share.com/s/ef34c39834c64?la=id", "Asupan 20"),
]

cur.execute("SELECT COUNT(*) FROM links")
if cur.fetchone()[0] == 0:
    cur.executemany("INSERT INTO links (link, title) VALUES (?, ?)", INITIAL_LINKS)
    conn.commit()
    print("20 link awal berhasil dimasukkan.")

PROMOTE_DEFAULT = """✨ Selamat Datang di ExcellentArea ✨

Halo kak,
selamat bergabung di grup kami!

Buat kakak yang mau update
asupan terbaru setiap hari,
langsung aja kunjungi
website resmi kami:

🌐 https://excellentarea.vercel.app

Di sana update-nya paling cepat,
rapi, dan lengkap.

Jangan lupa bookmark halamannya ya kak,
biar ga ketinggalan update terbaru.

Terima kasih sudah bergabung,
enjoy di grup ini! 🙏"""

TG_WELCOME_DEFAULT = """👋 Welcome, {user}!

Thank you for joining the Excellent Area community.

Here you can get the latest updates every day, complete and fastest.

Please bookmark our official website so you never miss an update:
🌐 https://excellentarea.vercel.app

Don't forget to join our channel for the latest info:
📢 @excellentareainpo

If you have any questions or need help, feel free to contact our admin.

Thank you for joining, enjoy your stay! 🙏"""

def is_admin(user_id):
    return user_id == ADMIN_ID

def is_premium(user_id):
    if is_admin(user_id):
        return True
    cur.execute("SELECT user_id FROM premium WHERE user_id=?", (user_id,))
    return cur.fetchone() is not None

def get_ad():
    cur.execute("SELECT text, url FROM ads ORDER BY id DESC LIMIT 1")
    row = cur.fetchone()
    return row if row else None

def track_user(user):
    from datetime import datetime
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute("SELECT user_id FROM users WHERE user_id=?", (user.id,))
    if cur.fetchone() is None:
        cur.execute("INSERT INTO users (user_id, username, first_name, first_seen, last_seen, start_count) VALUES (?, ?, ?, ?, ?, 1)", (user.id, user.username or "", user.first_name or "", now, now))
    else:
        cur.execute("UPDATE users SET username=?, first_name=?, last_seen=?, start_count=start_count+1 WHERE user_id=?", (user.username or "", user.first_name or "", now, user.id))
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
    rows.append([InlineKeyboardButton("💬 Chat Owner", url=OWNER_URL)])
    ad = get_ad()
    if ad:
        ad_text, ad_url = ad
        rows.append([InlineKeyboardButton(f"📢 {ad_text}", url=ad_url)])
    return InlineKeyboardMarkup(rows)

async def is_joined(user_id, context):
    if is_premium(user_id):
        return True
    try:
        member = await context.bot.get_chat_member(chat_id=CHANNEL, user_id=user_id)
        if member.status not in ["member", "administrator", "creator"]:
            return False
    except Exception as e:
        print(f"Gagal cek channel: {e}")
        return False
    if GROUP_ID:
        try:
            member2 = await context.bot.get_chat_member(chat_id=int(GROUP_ID), user_id=user_id)
            if member2.status not in ["member", "administrator", "creator"]:
                return False
        except Exception as e:
            print(f"Gagal cek grup: {e}")
            return False
    return True

async def force_join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await is_joined(update.effective_user.id, context):
        return True
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Join Channel", url="https://t.me/excellentareainpo")],
        [InlineKeyboardButton("✅ Join Grup", url=GROUP_LINK)],
        [InlineKeyboardButton("⭐ Beli Premium - 1 Stars", callback_data="buy_premium")],
        [InlineKeyboardButton("💬 Chat Owner", url=OWNER_URL)]
    ])
    msg_text = "Anda harus bergabung ke channel & grup atau beli Premium terlebih dahulu untuk menggunakan bot ini.\n\nPremium hanya 1 Stars, sekali bayar langsung bisa akses tanpa join channel & grup."
    if update.callback_query:
        await update.callback_query.answer("Anda belum bergabung / belum premium.", show_alert=True)
        m = await update.callback_query.message.reply_text(msg_text, reply_markup=kb)
        schedule_delete(m)
    else:
        m = await update.message.reply_text(msg_text, reply_markup=kb)
        schedule_delete(update.message, 3)
        schedule_delete(m)
    return False

def cek_limit_jpm(user_id, limit_harian=5):
    from datetime import datetime
    hari_ini = datetime.now().strftime("%Y-%m-%d")
    cur.execute("SELECT jumlah FROM jpm_log WHERE user_id=? AND tanggal=?", (user_id, hari_ini))
    row = cur.fetchone()
    jumlah = row[0] if row else 0
    return jumlah < limit_harian, jumlah

def tambah_jpm(user_id):
    from datetime import datetime
    hari_ini = datetime.now().strftime("%Y-%m-%d")
    cur.execute("INSERT INTO jpm_log (user_id, tanggal, jumlah) VALUES (?, ?, 1) ON CONFLICT(user_id, tanggal) DO UPDATE SET jumlah=jumlah+1", (user_id, hari_ini))
    conn.commit()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    if not await force_join(update, context):
        return
    schedule_delete(update.message, 3)
    kb_inline = InlineKeyboardMarkup([
        [InlineKeyboardButton("🌐 Kunjungi Website", url=WEBSITE)],
        [InlineKeyboardButton("📂 Lihat Daftar Link", callback_data="page_1")],
        [InlineKeyboardButton("💬 Chat Owner", url=OWNER_URL)],
        [InlineKeyboardButton("📢 Endorse / Iklan", url=OWNER_URL)]
    ])
    if not is_premium(update.effective_user.id):
        rows = kb_inline.inline_keyboard
        rows.append([InlineKeyboardButton("⭐ Beli Premium - 1 Stars", callback_data="buy_premium")])
        kb_inline = InlineKeyboardMarkup(rows)
    ad = get_ad()
    if ad:
        rows = kb_inline.inline_keyboard
        rows.append([InlineKeyboardButton(f"📢 {ad[0]}", url=ad[1])])
        kb_inline = InlineKeyboardMarkup(rows)
    kb_bawah = ReplyKeyboardMarkup([
        [KeyboardButton("📂 Daftar Link"), KeyboardButton("🌐 Website")],
        [KeyboardButton("⭐ Premium"), KeyboardButton("❓ Bantuan")]
    ], resize_keyboard=True, one_time_keyboard=False)
    status = "Premium ⭐" if is_premium(update.effective_user.id) else "Gratis"
    ad_text = f"\n\n📢 Sponsor: {ad[0]}" if ad else ""
    m = await update.message.reply_text(f"Selamat datang.\n\nStatus kamu: {status}{ad_text}\n\nSilakan pilih menu di bawah ini:", reply_markup=kb_inline)
    await update.message.reply_text("Pilih menu:", reply_markup=kb_bawah)
    schedule_delete(m)

async def premium_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    schedule_delete(update.message, 3)
    if is_premium(update.effective_user.id):
        m = await update.message.reply_text("Kamu sudah Premium ⭐\n\nKamu bisa akses semua Asupan tanpa join channel.")
        schedule_delete(m)
        return
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("⭐ Beli Premium - 1 Stars", callback_data="buy_premium")],
        [InlineKeyboardButton("💬 Chat Owner", url=OWNER_URL)]
    ])
    m = await update.message.reply_text("Premium hanya 1 Stars ⭐\n\nKeuntungan Premium:\n• Nggak perlu join channel\n• Bisa langsung buka semua Asupan\n• Sekali bayar, selamanya premium", reply_markup=kb)
    schedule_delete(m)

async def buy_premium(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if is_premium(query.from_user.id):
        await query.answer("Kamu sudah Premium ⭐", show_alert=True)
        return
    prices = [LabeledPrice("Premium Excellent Area", PREMIUM_PRICE)]
    await context.bot.send_invoice(
        chat_id=query.from_user.id,
        title="Premium Excellent Area",
        description="Premium selamanya, tanpa perlu join channel. Harga hanya 1 Stars.",
        payload="premium_1star",
        provider_token="",
        currency="XTR",
        prices=prices,
    )

async def precheckout_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.pre_checkout_query
    if query.invoice_payload != "premium_1star":
        await query.answer(ok=False, error_message="Payload tidak valid")
        return
    await query.answer(ok=True)

async def successful_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    from datetime import datetime
    user = update.effective_user
    track_user(user)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute("INSERT OR IGNORE INTO premium (user_id, username, bought_at) VALUES (?, ?, ?)", (user.id, user.username or "", now))
    conn.commit()
    await update.message.reply_text("Pembayaran berhasil ⭐\n\nKamu sekarang sudah Premium selamanya!\n\nSekarang kamu bisa langsung buka Daftar Link tanpa join channel.")
    try:
        await context.bot.send_message(chat_id=ADMIN_ID, text=f"⭐ Ada yang beli Premium 1 Stars!\n\nUser: @{user.username or '-'} ({user.id})\nNama: {user.first_name}\nWaktu: {now}")
    except:
        pass

async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    schedule_delete(update.message, 3)
    if not is_admin(update.effective_user.id):
        m = await update.message.reply_text("Maaf, hanya owner yang bisa melihat statistik.")
        schedule_delete(m)
        return
    cur.execute("SELECT COUNT(*) FROM users")
    total_users = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM premium")
    total_premium = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM links")
    total_links = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM users WHERE date(last_seen)=date('now','localtime')")
    active_today = cur.fetchone()[0]
    cur.execute("SELECT username, first_name, last_seen, start_count FROM users ORDER BY last_seen DESC LIMIT 10")
    recent = cur.fetchall()
    ad = get_ad()
    text = "📊 Statistik Bot Excellent Area\n\n"
    text += f"• Total User: {total_users}\n"
    text += f"• User Aktif Hari Ini: {active_today}\n"
    text += f"• Total Premium: {total_premium} ⭐\n"
    text += f"• Total Link: {total_links}\n"
    text += f"• Iklan Aktif: {ad[0] if ad else '-'}\n\n"
    text += "10 User Terakhir:\n"
    for uname, fname, last, cnt in recent:
        text += f"- @{uname or '-'} ({fname}) - {last} - {cnt}x start\n"
    m = await update.message.reply_text(text)
    schedule_delete(m, 60)

async def id_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    schedule_delete(update.message, 3)
    target = update.effective_user
    if update.message.reply_to_message and update.message.reply_to_message.from_user:
        target = update.message.reply_to_message.from_user
    elif context.args:
        if not is_admin(update.effective_user.id):
            m = await update.message.reply_text("Maaf, hanya owner yang bisa cek ID orang lain pake angka.")
            schedule_delete(m)
            return
        try:
            target_id = int(context.args[0])
            cur.execute("SELECT user_id, username, first_name, first_seen, last_seen, start_count FROM users WHERE user_id=?", (target_id,))
            row = cur.fetchone()
            if row:
                premium = "⭐ Premium" if is_premium(target_id) else "Gratis"
                joined = await is_joined(target_id, context)
                text = f"👤 Info User\n\nID: {row[0]}\nUsername: @{row[1] or '-'}\nNama: {row[2]}\nStatus: {premium}\nJoin Channel: {'Ya' if joined else 'Tidak'}\nPertama kali: {row[3]}\nTerakhir aktif: {row[4]}\nTotal /start: {row[5]}x"
                m = await update.message.reply_text(text)
                schedule_delete(m, 30)
                return
            else:
                m = await update.message.reply_text("User itu belum pernah /start bot ini.")
                schedule_delete(m)
                return
        except:
            m = await update.message.reply_text("Format salah. Contoh: /id 9137351243")
            schedule_delete(m)
            return
    premium = "⭐ Premium" if is_premium(target.id) else "Gratis"
    joined = await is_joined(target.id, context)
    text = f"👤 Info User\n\nID: {target.id}\nUsername: @{target.username or '-'}\nNama: {target.first_name}\nStatus: {premium}\nJoin Channel: {'Ya' if joined else 'Tidak'}"
    m = await update.message.reply_text(text)
    schedule_delete(m, 30)

async def myinfo_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await id_cmd(update, context)

async def endorse_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    schedule_delete(update.message, 3)
    text = "📢 PENAWARAN KERJA SAMA / ENDORSE 📢\n\nHalo, kami membuka layanan promosi untuk channel, bot, website, maupun produk Anda melalui Bot Excellent Area.\n\nBerikut daftar harga resmi kami:\n\n1. PIN DI BOT\n- 1 Hari : Rp 10.000\n- 3 Hari : Rp 25.000\n- 7 Hari : Rp 50.000\n- 30 Hari : Rp 150.000\n\n2. BROADCAST KE SELURUH PENGGUNA\n- 1x Broadcast : Rp 5.000\n- 3x Broadcast : Rp 12.000\n\n3. PAKET KOMBINASI (PIN + BROADCAST)\n- 1 Hari + 1x Broadcast : Rp 15.000\n- 3 Hari + 1x Broadcast : Rp 30.000\n- 7 Hari + 2x Broadcast : Rp 60.000\n\nPembayaran: QRIS, DANA, dan OVO\n\nUntuk pemesanan, silakan hubungi admin kami."
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("💬 Chat Owner", url=OWNER_URL)]])
    m = await update.message.reply_text(text, reply_markup=kb)
    schedule_delete(m, 60)

async def setad_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    schedule_delete(update.message, 3)
    if not is_admin(update.effective_user.id):
        m = await update.message.reply_text("Maaf, hanya owner yang bisa pasang iklan.")
        schedule_delete(m)
        return
    if not context.args:
        m = await update.message.reply_text("Format salah.\n\nContoh: /setad Jasa Top Up|https://t.me/contoh")
        schedule_delete(m)
        return
    full = " ".join(context.args)
    if "|" not in full:
        m = await update.message.reply_text("Harus pake | sebagai pemisah.\n\nContoh: /setad Jasa Top Up|https://t.me/contoh")
        schedule_delete(m)
        return
    ad_text, ad_url = [x.strip() for x in full.split("|", 1)]
    cur.execute("DELETE FROM ads")
    cur.execute("INSERT INTO ads (text, url) VALUES (?, ?)", (ad_text, ad_url))
    conn.commit()
    m = await update.message.reply_text(f"Iklan berhasil dipasang.\n\n📢 {ad_text}\n{ad_url}")
    schedule_delete(m)

async def delad_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    schedule_delete(update.message, 3)
    if not is_admin(update.effective_user.id):
        m = await update.message.reply_text("Maaf, hanya owner yang bisa hapus iklan.")
        schedule_delete(m)
        return
    cur.execute("DELETE FROM ads")
    conn.commit()
    m = await update.message.reply_text("Iklan berhasil dihapus.")
    schedule_delete(m)

async def broadcast_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    schedule_delete(update.message, 3)
    if not is_admin(update.effective_user.id):
        m = await update.message.reply_text("Maaf, hanya owner yang bisa broadcast.")
        schedule_delete(m)
        return
    full_text = update.message.text
    if len(full_text.split(" ", 1)) < 2:
        m = await update.message.reply_text("Format salah.\n\nContoh: /broadcast Halo semua, ada Asupan baru!")
        schedule_delete(m)
        return
    text = full_text.split(" ", 1)[1].strip()
    cur.execute("SELECT user_id FROM users")
    users = [r[0] for r in cur.fetchall()]
    if not users:
        m = await update.message.reply_text("Belum ada user yang terdaftar.")
        schedule_delete(m)
        return
    sent = 0
    failed = 0
    status = await update.message.reply_text(f"Broadcast dimulai ke {len(users)} user...")
    for uid in users:
        try:
            await context.bot.send_message(chat_id=uid, text=text)
            sent += 1
        except:
            failed += 1
        await asyncio.sleep(0.05)
    await status.edit_text(f"Broadcast selesai.\n\nBerhasil: {sent}\nGagal: {failed}")

async def website_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await force_join(update, context):
        return
    schedule_delete(update.message, 3)
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🌐 Buka Website", url=WEBSITE)],
        [InlineKeyboardButton("💬 Chat Owner", url=OWNER_URL)]
    ])
    ad = get_ad()
    if ad:
        kb.inline_keyboard.append([InlineKeyboardButton(f"📢 {ad[0]}", url=ad[1])])
        kb = InlineKeyboardMarkup(kb.inline_keyboard)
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

async def addall_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    schedule_delete(update.message, 3)
    if not is_admin(update.effective_user.id):
        m = await update.message.reply_text("Maaf, hanya owner.")
        schedule_delete(m)
        return
    if not context.args:
        m = await update.message.reply_text("Format: /addall link1 link2 link3 ...")
        schedule_delete(m)
        return
    count = 0
    for link in context.args:
        if link.startswith("http"):
            cur.execute("SELECT COUNT(*) FROM links")
            total = cur.fetchone()[0]
            title = f"Asupan {total + 1}"
            cur.execute("INSERT INTO links (link, title) VALUES (?, ?)", (link, title))
            count += 1
    conn.commit()
    m = await update.message.reply_text(f"Berhasil tambah {count} link sekaligus sayang 😍")
    schedule_delete(m)

async def list_links(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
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

async def jadibotwa_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    schedule_delete(update.message, 3)
    if not is_premium(update.effective_user.id):
        m = await update.message.reply_text("❌ Fitur ini khusus Owner & Member Premium ⭐\n\nBeli premium dulu cuma 1 Stars, langsung bisa pake /jadibotwa.")
        schedule_delete(m)
        return
    WAITING_JADIBOTWA.add(update.effective_user.id)
    m = await update.message.reply_text("🤖 Jadi Bot WA\n\nKirim nomer WA yang mau dijadiin bot.\nFormat: 628xxxxxx (pake 62, tanpa +)\n\nContoh: 6285181873070")
    schedule_delete(m, 60)

async def jadibotwa_number(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    WAITING_JADIBOTWA.discard(user_id)
    schedule_delete(update.message, 3)
    nomor = update.message.text.strip().replace("+","").replace(" ","").replace("-","")
    if nomor.startswith("0"):
        nomor = "62" + nomor[1:]
    if not nomor.isdigit() or len(nomor) < 10:
        m = await update.message.reply_text("❌ Nomer ga valid. Kirim lagi pake /jadibotwa\nFormat: 628xxxxxx")
        schedule_delete(m)
        return
    status = await update.message.reply_text(f"⏳ Lagi bikin QR buat {nomor}...\nTunggu sebentar ya.")
    try:
        async with httpx.AsyncClient(timeout=40) as client:
            r = await client.get(f"{WA_API_URL}/qr/{nomor}", headers={"x-api-key": WA_API_KEY})
            ctype = r.headers.get("Content-Type", "")
            if r.status_code == 200 and "image" in ctype:
                await status.delete()
                m = await update.message.reply_photo(photo=r.content, caption=f"📱 Scan QR ini pake WA nomor {nomor}\n\nWA > Titik tiga > Perangkat Tertaut > Tautkan perangkat > Scan QR\n\nQR berlaku 20 detik, kalo gagal kirim /jadibotwa lagi")
                schedule_delete(m, 120)
                return
            if r.status_code == 200 and "application/json" in ctype:
                try:
                    if r.json().get("connected"):
                        await status.edit_text(f"✅ WA {nomor} udah terhubung!")
                        schedule_delete(status, 60)
                        return
                except:
                    pass
            r2 = await client.post(f"{WA_API_URL}/control/start", headers={"x-api-key": WA_API_KEY}, json={"number": nomor})
            try:
                data = r2.json()
                code = data.get("pairing_code", "") or r2.text.strip()
            except:
                code = r2.text.strip()
            if code == "WA dinyalain":
                await status.edit_text(f"✅ WA {nomor} udah terhubung!")
            elif code:
                await status.edit_text(f"🔐 Pairing Code buat {nomor}:\n\n{code}\n\nCara pairing:\n1. Buka WA di HP nomer {nomor}\n2. Titik tiga > Perangkat Tertaut\n3. Tautkan dengan nomor telepon\n4. Masukin code di atas, cepet <30 detik")
            else:
                await status.edit_text(f"❌ Gagal pairing ke {nomor}")
            schedule_delete(status, 120)
    except Exception as e:
        await status.edit_text(f"❌ Gagal pairing ke {nomor}: {e}\n\nPastiin bot WA lagi online ya.")

async def jpm_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    schedule_delete(update.message, 3)
    if not is_premium(update.effective_user.id):
        m = await update.message.reply_text("❌ Khusus Premium ⭐\nBeli premium dulu cuma 1 Stars.")
        schedule_delete(m)
        return
    bisa, sudah = cek_limit_jpm(update.effective_user.id)
    if not bisa:
        m = await update.message.reply_text(f"❌ Limit JPM harian habis!\n\nKamu udah JPM {sudah}x hari ini.\nLimit: 5x per hari.\nLanjut besok ya.")
        schedule_delete(m)
        return
    full = update.message.text
    if len(full.split(" ", 1)) < 2:
        m = await update.message.reply_text("Format: /jpm <teks>\nContoh: /jpm Halo semua ada asupan baru!\n\nKalo mau tag member: /jpm tag Halo semua!")
        schedule_delete(m)
        return
    tambah_jpm(update.effective_user.id)
    teks = full.split(" ", 1)[1].strip()
    tag = False
    if teks.startswith("tag "):
        tag = True
        teks = teks[4:].strip()
    status = await update.message.reply_text(f"⏳ JPM dikirim ke semua grup... (Limit kamu: {sudah+1}/5 hari ini)\n\n{teks[:100]}")
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post(f"{WA_API_URL}/jpm", headers={"x-api-key": WA_API_KEY}, json={"text": teks, "tag": tag})
            if r.status_code == 429:
                await status.edit_text(f"❌ {r.json().get('error','Kena limit WA')}")
            else:
                await status.edit_text(f"✅ JPM dimulai!\n\nTag: {'Ya' if tag else 'Tidak'}\n\nBot WA lagi broadcast, jeda 5 detik per grup, max 20 grup.")
    except Exception as e:
        await status.edit_text(f"❌ Gagal JPM: {e}\nPastiin bot WA lagi online.")
    schedule_delete(status, 60)

async def listgc_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    schedule_delete(update.message, 3)
    if not is_premium(update.effective_user.id):
        m = await update.message.reply_text("❌ Khusus Premium ⭐")
        schedule_delete(m)
        return
    status = await update.message.reply_text("⏳ Ngambil daftar grup...")
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.get(f"{WA_API_URL}/groups", headers={"x-api-key": WA_API_KEY})
            data = r.json()
            if not data.get("connected"):
                await status.edit_text("❌ WA belum terhubung. Pairing dulu pake /jadibotwa")
                return
            groups = data.get("groups", [])
            if not groups:
                await status.edit_text("Bot WA lu belum join grup manapun.")
                return
            text = f"📋 Bot WA lu udah join {len(groups)} grup:\n\n"
            for i,g in enumerate(groups,1):
                text += f"{i}. {g['name']}\n"
            await status.edit_text(text)
    except Exception as e:
        await status.edit_text(f"❌ Gagal: {e}")
    schedule_delete(status, 60)

async def setwelcome_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    schedule_delete(update.message, 3)
    if not is_premium(update.effective_user.id):
        m = await update.message.reply_text("❌ Khusus Premium ⭐")
        schedule_delete(m)
        return
    full = update.message.text
    if len(full.split(" ", 1)) < 2:
        m = await update.message.reply_text("Format: /setwelcome <teks>\nContoh: /setwelcome Halo @user selamat datang di grup!")
        schedule_delete(m)
        return
    teks = full.split(" ", 1)[1].strip()
    cur.execute("INSERT INTO welcome_cfg (id, welcome) VALUES (1, ?) ON CONFLICT(id) DO UPDATE SET welcome=excluded.welcome", (teks,))
    conn.commit()
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            await client.post(f"{WA_API_URL}/setwelcome", headers={"x-api-key": WA_API_KEY}, json={"text": teks})
    except:
        pass
    m = await update.message.reply_text(f"✅ Welcome berhasil diset!\n\n{teks}")
    schedule_delete(m, 60)

async def setgoodbye_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    schedule_delete(update.message, 3)
    if not is_premium(update.effective_user.id):
        m = await update.message.reply_text("❌ Khusus Premium ⭐")
        schedule_delete(m)
        return
    full = update.message.text
    if len(full.split(" ", 1)) < 2:
        m = await update.message.reply_text("Format: /setgoodbye <teks>\nContoh: /setgoodbye @user keluar, dadah!")
        schedule_delete(m)
        return
    teks = full.split(" ", 1)[1].strip()
    cur.execute("INSERT INTO welcome_cfg (id, goodbye) VALUES (1, ?) ON CONFLICT(id) DO UPDATE SET goodbye=excluded.goodbye", (teks,))
    conn.commit()
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            await client.post(f"{WA_API_URL}/setgoodbye", headers={"x-api-key": WA_API_KEY}, json={"text": teks})
    except:
        pass
    m = await update.message.reply_text(f"✅ Goodbye berhasil diset!\n\n{teks}")
    schedule_delete(m, 60)

async def welcome_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    schedule_delete(update.message, 3)
    cur.execute("SELECT welcome, goodbye FROM welcome_cfg WHERE id=1")
    row = cur.fetchone()
    w = row[0] if row and row[0] else "- Belum diset -"
    g = row[1] if row and row[1] else "- Belum diset -"
    cur.execute("SELECT teks, aktif FROM promote_cfg WHERE id=1")
    prow = cur.fetchone()
    p = prow[0] if prow and prow[0] else "- Belum diset -"
    pa = "ON" if prow and prow[1] else "OFF"
    m = await update.message.reply_text(f"👋 Welcome / Goodbye / Promote\n\nWelcome:\n{w}\n\nGoodbye:\n{g}\n\nAuto Promote ({pa}):\n{p}\n\nGanti pake /setwelcome, /setgoodbye, /setpromote")
    schedule_delete(m, 60)

async def delwelcome_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    schedule_delete(update.message, 3)
    if not is_premium(update.effective_user.id):
        m = await update.message.reply_text("❌ Khusus Premium ⭐")
        schedule_delete(m)
        return
    cur.execute("UPDATE welcome_cfg SET welcome=NULL, goodbye=NULL WHERE id=1")
    conn.commit()
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            await client.post(f"{WA_API_URL}/setwelcome", headers={"x-api-key": WA_API_KEY}, json={"text": ""})
            await client.post(f"{WA_API_URL}/setgoodbye", headers={"x-api-key": WA_API_KEY}, json={"text": ""})
    except:
        pass
    m = await update.message.reply_text("✅ Welcome & Goodbye dihapus.")
    schedule_delete(m, 60)

async def setpromote_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    schedule_delete(update.message, 3)
    if not is_premium(update.effective_user.id):
        m = await update.message.reply_text("❌ Khusus Premium ⭐")
        schedule_delete(m)
        return
    full = update.message.text
    if len(full.split(" ", 1)) < 2:
        m = await update.message.reply_text("Format: /setpromote <teks>\nKalo mau pake default: /setpromote default")
        schedule_delete(m)
        return
    isi = full.split(" ", 1)[1].strip()
    teks = PROMOTE_DEFAULT if isi == "default" else isi
    cur.execute("INSERT INTO promote_cfg (id, teks, aktif) VALUES (1, ?, 1) ON CONFLICT(id) DO UPDATE SET teks=excluded.teks, aktif=1", (teks,))
    conn.commit()
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            await client.post(f"{WA_API_URL}/setpromote", headers={"x-api-key": WA_API_KEY}, json={"text": teks, "aktif": True})
    except:
        pass
    m = await update.message.reply_text(f"✅ Auto Promote ON!\n\n{teks}")
    schedule_delete(m, 60)

async def promote_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    schedule_delete(update.message, 3)
    if not is_premium(update.effective_user.id):
        m = await update.message.reply_text("❌ Khusus Premium ⭐")
        schedule_delete(m)
        return
    if not context.args or context.args[0] not in ["on","off"]:
        m = await update.message.reply_text("Format: /promote on / off")
        schedule_delete(m)
        return
    aktif = 1 if context.args[0]=="on" else 0
    cur.execute("INSERT INTO promote_cfg (id, teks, aktif) VALUES (1, ?, ?) ON CONFLICT(id) DO UPDATE SET aktif=excluded.aktif", (PROMOTE_DEFAULT, aktif))
    conn.commit()
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            await client.post(f"{WA_API_URL}/setpromote", headers={"x-api-key": WA_API_KEY}, json={"aktif": bool(aktif)})
    except:
        pass
    m = await update.message.reply_text(f"✅ Auto Promote {'ON' if aktif else 'OFF'}")
    schedule_delete(m, 60)

async def delpromote_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    schedule_delete(update.message, 3)
    if not is_premium(update.effective_user.id):
        m = await update.message.reply_text("❌ Khusus Premium ⭐")
        schedule_delete(m)
        return
    cur.execute("DELETE FROM promote_cfg WHERE id=1")
    conn.commit()
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            await client.post(f"{WA_API_URL}/setpromote", headers={"x-api-key": WA_API_KEY}, json={"text": "", "aktif": False})
    except:
        pass
    m = await update.message.reply_text("✅ Auto Promote dihapus.")
    schedule_delete(m, 60)

def get_tg_welcome():
    cur.execute("SELECT teks, aktif FROM tg_welcome_cfg WHERE id=1")
    row = cur.fetchone()
    if row and row[1]:
        return row[0]
    return TG_WELCOME_DEFAULT if not row else None

async def welcome_new_member(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.new_chat_members:
        return
    teks_template = get_tg_welcome()
    if not teks_template:
        return
    for member in update.message.new_chat_members:
        if member.is_bot:
            continue
        user_mention = f"@{member.username}" if member.username else member.first_name
        teks = teks_template.replace("{user}", user_mention)
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Join Channel", url="https://t.me/excellentareainpo")],
            [InlineKeyboardButton("🌐 Kunjungi Website", url=WEBSITE)]
        ])
        try:
            await update.message.reply_text(teks, reply_markup=kb)
        except Exception as e:
            print(f"Gagal welcome member baru: {e}")

async def settgwelcome_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    schedule_delete(update.message, 3)
    if not is_admin(update.effective_user.id):
        m = await update.message.reply_text("❌ Khusus Owner!")
        schedule_delete(m)
        return
    full = update.message.text
    if len(full.split(" ", 1)) < 2:
        m = await update.message.reply_text("Format: /settgwelcome <teks>\nPake {user} buat nyebut nama member.\nContoh: /settgwelcome Halo {user} selamat datang!")
        schedule_delete(m)
        return
    teks = full.split(" ", 1)[1].strip()
    cur.execute("INSERT INTO tg_welcome_cfg (id, teks, aktif) VALUES (1, ?, 1) ON CONFLICT(id) DO UPDATE SET teks=excluded.teks, aktif=1", (teks,))
    conn.commit()
    m = await update.message.reply_text(f"✅ Auto Sapa Telegram berhasil diset!\n\n{teks}")
    schedule_delete(m, 60)

async def deltgwelcome_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    schedule_delete(update.message, 3)
    if not is_admin(update.effective_user.id):
        m = await update.message.reply_text("❌ Khusus Owner!")
        schedule_delete(m)
        return
    cur.execute("UPDATE tg_welcome_cfg SET aktif=0 WHERE id=1")
    conn.commit()
    m = await update.message.reply_text("✅ Auto Sapa Telegram dimatikan.")
    schedule_delete(m, 60)

async def handle_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    track_user(update.effective_user)
    if update.effective_user.id in WAITING_JADIBOTWA:
        await jadibotwa_number(update, context)
        return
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
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🌐 Buka Website", url=WEBSITE)],
            [InlineKeyboardButton("💬 Chat Owner", url=OWNER_URL)]
        ])
        ad = get_ad()
        if ad:
            kb.inline_keyboard.append([InlineKeyboardButton(f"📢 {ad[0]}", url=ad[1])])
            kb = InlineKeyboardMarkup(kb.inline_keyboard)
        m = await update.message.reply_text("Silakan kunjungi website resmi kami:", reply_markup=kb)
        schedule_delete(m)
    elif text == "⭐ Premium":
        if is_premium(update.effective_user.id):
            m = await update.message.reply_text("Kamu sudah Premium ⭐")
            schedule_delete(m)
        else:
            kb = InlineKeyboardMarkup([
                [InlineKeyboardButton("⭐ Beli Premium - 1 Stars", callback_data="buy_premium")],
                [InlineKeyboardButton("💬 Chat Owner", url=OWNER_URL)]
            ])
            m = await update.message.reply_text("Premium hanya 1 Stars ⭐\n\nSekali bayar, selamanya premium, nggak perlu join channel.", reply_markup=kb)
            schedule_delete(m)
    elif text == "❓ Bantuan":
        m = await update.message.reply_text("Bantuan:\n\n• 📂 Daftar Link - Melihat semua link\n• 🌐 Website - Membuka website\n• ⭐ Premium - Beli premium 1 Stars\n• /jadibotwa - Jadiin nomer WA jadi bot (khusus Premium)\n• /jpm <teks> - Broadcast WA ke semua grup (limit 5x/hari)\n• /jpm tag <teks> - Broadcast + tag member\n• /listgc - Liat daftar grup bot WA\n• /setwelcome <teks> - Set welcome grup WA\n• /setgoodbye <teks> - Set goodbye grup WA\n• /setpromote - Set auto promote saat join\n• /promote on/off - Nyalain/matiin auto promote\n• /delpromote - Hapus auto promote\n• /welcome - Liat welcome/goodbye/promote\n• /delwelcome - Hapus welcome/goodbye\n• /settgwelcome <teks> - Set auto sapa member baru di grup Telegram (khusus owner)\n• /deltgwelcome - Matiin auto sapa Telegram\n• /id - Cek ID kamu\n• /cekid - Cek ID kamu\n• /myinfo - Info kamu\n• /endorse - Harga endorse\n• /stats - Statistik (khusus owner)\n• /setad - Pasang iklan (khusus owner)\n• /broadcast - Kirim iklan ke semua user (khusus owner)")
        schedule_delete(m)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    track_user(query.from_user)
    if data == "buy_premium":
        await buy_premium(update, context)
        return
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
    app.add_handler(CommandHandler("addall", addall_cmd))
    app.add_handler(CommandHandler("list", list_links))
    app.add_handler(CommandHandler("del", del_link))
    app.add_handler(CommandHandler("website", website_cmd))
    app.add_handler(CommandHandler("premium", premium_cmd))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CommandHandler("id", id_cmd))
    app.add_handler(CommandHandler("cekid", id_cmd))
    app.add_handler(CommandHandler("myinfo", myinfo_cmd))
    app.add_handler(CommandHandler("userinfo", id_cmd))
    app.add_handler(CommandHandler("endorse", endorse_cmd))
    app.add_handler(CommandHandler("setad", setad_cmd))
    app.add_handler(CommandHandler("delad", delad_cmd))
    app.add_handler(CommandHandler("broadcast", broadcast_cmd))
    app.add_handler(CommandHandler("jadibotwa", jadibotwa_cmd))
    app.add_handler(CommandHandler("jpm", jpm_cmd))
    app.add_handler(CommandHandler("listgc", listgc_cmd))
    app.add_handler(CommandHandler("setwelcome", setwelcome_cmd))
    app.add_handler(CommandHandler("setgoodbye", setgoodbye_cmd))
    app.add_handler(CommandHandler("welcome", welcome_cmd))
    app.add_handler(CommandHandler("delwelcome", delwelcome_cmd))
    app.add_handler(CommandHandler("setpromote", setpromote_cmd))
    app.add_handler(CommandHandler("promote", promote_cmd))
    app.add_handler(CommandHandler("delpromote", delpromote_cmd))
    app.add_handler(CommandHandler("settgwelcome", settgwelcome_cmd))
    app.add_handler(CommandHandler("deltgwelcome", deltgwelcome_cmd))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(PreCheckoutQueryHandler(precheckout_callback))
    app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, successful_payment))
    app.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, welcome_new_member))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_button))
    print("Bot berjalan...")
    app.run_polling()

if __name__ == "__main__":
    main()
