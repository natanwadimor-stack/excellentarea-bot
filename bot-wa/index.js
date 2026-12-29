const { default: makeWASocket, useMultiFileAuthState, DisconnectReason } = require('@whiskeysockets/baileys');
const express = require('express');
const qrcode = require('qrcode-terminal');
const fs = require('fs');

const app = express();
app.use(express.json());

const WA_API_KEY = process.env.WA_API_KEY || "ganti-rahasia-lu";
const OWNER_NUMBER = process.env.OWNER_NUMBER || "628xxx";
const WEBSITE = "https://excellentarea.vercel.app";
const MAX_WELCOME_PER_DAY = 20;

let sock = null;
let isRunning = false;
let lastJoin = 0;
let welcomeCount = 0;
let welcomeDate = new Date().toDateString();

async function startWA() {
  if (isRunning) return "WA udah nyala";
  const { state, saveCreds } = await useMultiFileAuthState('./session');
  sock = makeWASocket({ auth: state, printQRInTerminal: false });
  isRunning = true;

  sock.ev.on('creds.update', saveCreds);
  sock.ev.on('connection.update', (update) => {
    const { connection, lastDisconnect, qr } = update;
    if (qr) qrcode.generate(qr, { small: true });
    if (connection === 'close') {
      isRunning = false;
      const shouldReconnect = lastDisconnect?.error?.output?.statusCode !== DisconnectReason.loggedOut;
      if (shouldReconnect) setTimeout(startWA, 5000);
    }
    if (connection === 'open') console.log('WA terhubung!');
  });

  sock.ev.on('messages.upsert', async ({ messages }) => {
    const msg = messages[0];
    if (!msg.message) return;
    const from = msg.key.remoteJid;
    const sender = msg.key.participant || from;
    const text = msg.message.conversation || msg.message.extendedTextMessage?.text || "";
    if (!sender.includes(OWNER_NUMBER)) return;

    if (text.startsWith('.join ')) {
      const now = Date.now();
      if (now - lastJoin < 30000) return sock.sendMessage(from, { text: "Sabar, tunggu 30 detik dulu biar ga kena banned." });
      lastJoin = now;
      const link = text.replace('.join ', '').trim();
      const code = link.split('/').pop()?.split('?')[0];
      if (!code) return sock.sendMessage(from, { text: "Link ga valid." });
      try {
        await sock.groupAcceptInvite(code);
        await sock.sendMessage(from, { text: "Berhasil join grup." });
      } catch (e) {
        await sock.sendMessage(from, { text: "Gagal join: " + e.message });
      }
    }

    if (text === '.ping') {
      await sock.sendMessage(from, { text: "Pong! Bot WA aman online." });
    }

    if (text === '.status') {
      const today = new Date().toDateString();
      if (today !== welcomeDate) { welcomeDate = today; welcomeCount = 0; }
      await sock.sendMessage(from, { text: `Status Bot WA\nWelcome hari ini: ${welcomeCount}/${MAX_WELCOME_PER_DAY}` });
    }
  });

  sock.ev.on('group-participants.update', async (update) => {
    const { id, participants, action } = update;
    if (action !== 'add') return;

    const today = new Date().toDateString();
    if (today !== welcomeDate) {
      welcomeDate = today;
      welcomeCount = 0;
    }
    if (welcomeCount >= MAX_WELCOME_PER_DAY) return;

    const member = participants[0];
    const nomor = member.split('@')[0];

    await new Promise(r => setTimeout(r, 5000));

    try {
      const teks = `Halo @${nomor} 👋 Selamat datang di grup!\n\nKenalan dulu sama Excellent Area ya.\nWebsite hiburan dewasa 18+ yang update tiap hari, tanpa ribet.\n\n🌐 ${WEBSITE}\n\nFull update, loading cepet, ga perlu daftar.\nSilakan dijelajahi, tapi khusus 18+ aja ya.`;
      await sock.sendMessage(id, { text: teks, mentions: [member] });
      welcomeCount++;
      console.log(`Welcome terkirim ke ${id}, total: ${welcomeCount}/${MAX_WELCOME_PER_DAY}`);
    } catch (e) {
      console.log("Gagal kirim welcome:", e.message);
    }
  });

  return "WA dinyalain";
}

async function stopWA() {
  if (sock) { try { await sock.logout(); } catch {} sock = null; }
  isRunning = false;
  try { fs.rmSync('./session', { recursive: true, force: true }); } catch {}
  return "WA dimatiin";
}

app.post('/control/:action', async (req, res) => {
  if (req.headers['x-api-key'] !== WA_API_KEY) return res.status(403).send("Forbidden");
  const { action } = req.params;
  if (action === 'start') return res.send(await startWA());
  if (action === 'stop') return res.send(await stopWA());
  if (action === 'status') return res.send(isRunning ? "WA ONLINE" : "WA OFFLINE");
  res.status(404).send("Action ga ada");
});

app.get('/', (req, res) => res.send("Bot WA JPM Aman Online"));
app.listen(process.env.PORT || 3000, () => console.log("Server jalan"));
