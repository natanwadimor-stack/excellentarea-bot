const { default: makeWASocket, useMultiFileAuthState, DisconnectReason, fetchLatestBaileysVersion } = require('@whiskeysockets/baileys')
const express = require('express')
const QRCode = require('qrcode')
const pino = require('pino')
const fs = require('fs')
const path = require('path')

// Baileys does not catch errors in its message-retry task; without this one failed WhatsApp query exits the process
process.on('unhandledRejection', (err) => console.error('Unhandled rejection:', err))

const app = express()
app.use(express.json())
const PORT = process.env.PORT || 3000
const API_KEY = process.env.WA_API_KEY || 'excellentarea123'
const SESSION_DIR = process.env.SESSION_DIR || './session'
const WELCOME_FILE = path.join(SESSION_DIR, 'welcome.json')
const PROMOTE_FILE = path.join(SESSION_DIR, 'promote.json')
fs.mkdirSync(SESSION_DIR, { recursive: true })

let sock = null
let latestQR = null
let isConnected = false
let jpmCountHariIni = 0
let jpmTerakhir = 0
let welcomeText = ''
let goodbyeText = ''
let promoteText = `✨ Selamat Datang di ExcellentArea ✨\n\nHalo kak,\nselamat bergabung di grup kami!\n\nBuat kakak yang mau update\nasupan terbaru setiap hari,\nlangsung aja kunjungi\nwebsite resmi kami:\n\n🌐 https://excellentarea.vercel.app\n\nDi sana update-nya paling cepat,\nrapi, dan lengkap.\n\nJangan lupa bookmark halamannya ya kak,\nbiar ga ketinggalan update terbaru.\n\nTerima kasih sudah bergabung,\nenjoy di grup ini! 🙏`
let promoteAktif = true
const lastPromotePerGrup = {}

const LIMIT_PER_HARI = 100
const MAX_GRUP_PER_JPM = 20
const JEDA_MS = 5000
const COOLDOWN_MS = 60000
const PROMOTE_COOLDOWN_MS = 30 * 60 * 1000

function loadWelcome(){
  try{
    if(fs.existsSync(WELCOME_FILE)){
      const data = JSON.parse(fs.readFileSync(WELCOME_FILE,'utf8'))
      welcomeText = data.welcome || ''
      goodbyeText = data.goodbye || ''
    }
  }catch(e){}
}
function saveWelcome(){
  try{ fs.writeFileSync(WELCOME_FILE, JSON.stringify({welcome:welcomeText, goodbye:goodbyeText})) }catch(e){}
}
function loadPromote(){
  try{
    if(fs.existsSync(PROMOTE_FILE)){
      const d = JSON.parse(fs.readFileSync(PROMOTE_FILE,'utf8'))
      promoteText = d.text || promoteText
      promoteAktif = d.aktif !== false
    }
  }catch(e){}
}
function savePromote(){
  try{ fs.writeFileSync(PROMOTE_FILE, JSON.stringify({text:promoteText, aktif:promoteAktif})) }catch(e){}
}
loadWelcome()
loadPromote()

function auth(req,res,next){
  if(req.headers['x-api-key'] !== API_KEY) return res.status(401).json({error:'unauthorized'})
  next()
}

app.get('/', (req,res)=> res.send(`Bot WA ExcellentArea<br>Status: ${isConnected ? 'TERHUBUNG' : 'BELUM'}<br>JPM Hari Ini: ${jpmCountHariIni}/${LIMIT_PER_HARI}<br>Promote: ${promoteAktif ? 'ON' : 'OFF'}`))

app.get('/qr/:nomor', auth, async (req,res)=>{
  if(isConnected) return res.json({connected:true})
  if(!latestQR) return res.status(404).json({error:'QR belum siap'})
  res.set('Content-Type','image/png')
  const png = await QRCode.toBuffer(latestQR)
  res.send(png)
})

app.post('/control/start', auth, async (req,res)=>{
  const nomor = (req.body.number||'').replace(/[^0-9]/g,'')
  if(!nomor) return res.status(400).send('nomor kosong')
  if(isConnected) return res.send('WA dinyalain')
  if(!sock) return res.status(500).send('Bot belum nyala')
  try{
    const code = await sock.requestPairingCode(nomor)
    res.json({pairing_code: code?.match(/.{1,4}/g)?.join('-') || code})
  }catch(e){ res.send('Gagal: '+e.message) }
})

app.get('/groups', auth, async (req,res)=>{
  if(!sock || !isConnected) return res.json({connected:false})
  const groups = await sock.groupFetchAllParticipating()
  const list = Object.values(groups).map(g=>({id:g.id, name:g.subject}))
  res.json({connected:true, groups:list})
})

app.post('/jpm', auth, async (req,res)=>{
  if(!sock || !isConnected) return res.status(400).json({error:'WA belum terhubung'})
  const { text, tag } = req.body
  if(!text) return res.status(400).json({error:'teks kosong'})
  const now = Date.now()
  if(now - jpmTerakhir < COOLDOWN_MS) return res.status(429).json({error:'Tunggu 1 menit dulu, jangan spam'})
  if(jpmCountHariIni >= LIMIT_PER_HARI) return res.status(429).json({error:'Limit harian WA habis, lanjut besok'})
  jpmTerakhir = now
  res.json({ok:true, message:'JPM dimulai'})
  const groups = Object.values(await sock.groupFetchAllParticipating()).slice(0, MAX_GRUP_PER_JPM)
  for(const g of groups){
    if(jpmCountHariIni >= LIMIT_PER_HARI) break
    try{
      if(tag){
        const meta = await sock.groupMetadata(g.id)
        const mentions = meta.participants.map(p=>p.id)
        await sock.sendMessage(g.id, { text, mentions })
      } else {
        await sock.sendMessage(g.id, { text })
      }
      jpmCountHariIni++
    }catch(e){}
    await new Promise(r=>setTimeout(r, JEDA_MS))
  }
})

app.post('/setwelcome', auth, async (req,res)=>{
  welcomeText = req.body.text || ''
  saveWelcome()
  res.json({ok:true, welcome:welcomeText})
})

app.post('/setgoodbye', auth, async (req,res)=>{
  goodbyeText = req.body.text || ''
  saveWelcome()
  res.json({ok:true, goodbye:goodbyeText})
})

app.post('/setpromote', auth, async (req,res)=>{
  if(req.body.text !== undefined) promoteText = req.body.text
  if(req.body.aktif !== undefined) promoteAktif = req.body.aktif
  savePromote()
  res.json({ok:true, aktif:promoteAktif})
})

app.get('/welcome', auth, async (req,res)=>{
  res.json({welcome:welcomeText, goodbye:goodbyeText})
})

app.get('/promote', auth, async (req,res)=>{
  res.json({text:promoteText, aktif:promoteAktif})
})

app.listen(PORT, ()=> console.log('Server WA jalan di port '+PORT))

async function startBot(){
  const { state, saveCreds } = await useMultiFileAuthState(SESSION_DIR)
  const { version } = await fetchLatestBaileysVersion()
  sock = makeWASocket({ version, logger: pino({level:'silent'}), auth: state, printQRInTerminal:false })
  sock.ev.on('creds.update', saveCreds)
  sock.ev.on('connection.update', async (update)=>{
    const { connection, lastDisconnect, qr } = update
    if(qr) latestQR = qr
    if(connection==='open'){ isConnected=true; latestQR=null; console.log('✅ Bot WA Terhubung!') }
    if(connection==='close'){
      isConnected=false
      const code = lastDisconnect?.error?.output?.statusCode
      if(code !== DisconnectReason.loggedOut) setTimeout(startBot, 3000)
      else console.log('Logout, hapus folder session')
    }
  })
  sock.ev.on('group-participants.update', async (update)=>{
    if(!isConnected) return
    const { id, participants, action } = update
    try{
      const meta = await sock.groupMetadata(id)
      for(const p of participants){
        const userJid = p.id || p.jid || p
        const nomor = userJid.replace(/[^0-9]/g,'')
        if(action==='add'){
          if(welcomeText){
            let teks = welcomeText.replace(/@user/g, '@'+nomor).replace(/@grup/g, meta.subject)
            await sock.sendMessage(id, { text: teks, mentions: [userJid] })
            await new Promise(r=>setTimeout(r, 3000))
          }
          if(promoteAktif && promoteText){
            const now = Date.now()
            const terakhir = lastPromotePerGrup[id] || 0
            if(now - terakhir > PROMOTE_COOLDOWN_MS){
              lastPromotePerGrup[id] = now
              await sock.sendMessage(id, { text: promoteText })
            }
          }
        }
        if((action==='remove' || action==='leave') && goodbyeText){
          let teks = goodbyeText.replace(/@user/g, '@'+nomor).replace(/@grup/g, meta.subject)
          await sock.sendMessage(id, { text: teks, mentions: [userJid] })
        }
      }
    }catch(e){ console.log('Welcome/Promote error:', e.message) }
  })
}
startBot()
