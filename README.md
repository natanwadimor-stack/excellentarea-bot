# Excellent Area Bot

Bot Telegram untuk menyimpan dan mengelola link dengan sistem pagination.

## Fitur
- Force join channel @excellentareainpo
- Simpan link dengan perintah /add
- Daftar link dengan pagination (Halaman 1, 2, 3, dst)
- Tombol hapus langsung di setiap link
- Auto hapus pesan untuk menjaga kebersihan chat
- Tombol langsung ke website https://excellentarea.vercel.app

## Perintah
- /start - Memulai bot
- /add <link> [judul] - Menyimpan link baru
- /list [halaman] - Melihat daftar link
- /del <id> - Menghapus link berdasarkan ID
- /website - Membuka website resmi

## Cara Menjalankan di Railway
1. Fork / upload repo ini ke Railway
2. Tambahkan Variable:
   - TOKEN = Token bot dari @BotFather
   - DATABASE_PATH = /data/uc.db
3. Tambahkan Volume dengan mount path /data
4. Deploy

## Teknologi
- Python 3
- python-telegram-bot
- SQLite
- Railway

## Website
https://excellentarea.vercel.app

## Channel
https://t.me/excellentareainpo
