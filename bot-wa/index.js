const express = require('express');
const cors = require('cors');
const fs = require('fs');
const path = require('path');
const QRCode = require('qrcode');
const { default: makeWASocket, useMultiFileAuthState, DisconnectReason, fetchLatestBaileysVersion } = require('@whiskeysockets/baileys');
const pino = require('pino');
const app = express();
app.use(cors());
app.use(express.json());
const WA_API_KEY = process.env.WA_API_KEY || 'excellentarea123';
const PORT = process.env.PORT || 3000;
const sockets = {};
const qrStore = {};
function normalizePhone(num){
  let n = String(num||'').replace(/[^0-9]/g,'');
  if(!n) return '';
  if(n.startsWith('0')) n = '62' + n.slice(1);
  if(!n.startsWith('62')) n = '62' + n;
  return n;
}
function authFolder(num){ return path.join(__dirname,'sessions',num); }
async function createSocket(num){
  if(sockets[num]) return sockets[num];
  const folder = authFolder(num);
  fs.mkdirSync(folder,{recursive:true});
  const { state, saveCreds } = await useMultiFileAuthState(folder);
  const { version } = await fetchLatestBaileysVersion();
  const sock = makeWASocket({version,logger:pino({level:'silent'}),printQRInTerminal:false,auth:state,browser:['ExcellentArea','Chrome','1.0'],connectTimeoutMs:60000});
  sockets[num] = sock;
  sock.ev.on('creds.update', saveCreds);
  sock.ev.on('connection.update',(update)=>{
    const {connection,lastDisconnect,qr} = update;
    if(qr) qrStore[num] = qr;
    if(connection==='close'){
      const code = lastDisconnect?.error?.output?.statusCode;
      console.log(`[WA ${num}] putus code=${code}`);
      delete sockets[num];
      if(code !== DisconnectReason.loggedOut){ setTimeout(()=>createSocket(num).catch(()=>{}),3000); }
      else { try{ fs.rmSync(folder,{recursive:true,force:true}); }catch(e){} delete qrStore[num]; }
    }
    if(connection==='open'){ console.log(`[WA ${num}] terhubung`); delete qrStore[num]; }
  });
  return sock;
}
async function handleJadibot(req,res){
  const key = req.headers['x-api-key'];
  if(key !== WA_API_KEY) return res.status(403).json({error:'Forbidden'});
  const raw = req.body.phoneNumber || req.body.number || req.body.phone || req.body.to || req.body.target || '';
  const num = normalizePhone(raw);
  if(!num || num.length < 10) return res.status(400).json({error:'Nomor tidak valid'});
  try{
    let sock = sockets[num];
    if(sock && sock.user) return res.json({pairing_code:'WA dinyalain',status:'connected'});
    if(sock && !sock.user){ try{ sock.end(undefined); }catch(e){} delete sockets[num]; }
    sock = await createSocket(num);
    await new Promise(r=>setTimeout(r,1500));
    if(sock.user) return res.json({pairing_code:'WA dinyalain',status:'connected'});
    const code = await sock.requestPairingCode(num);
    const pairing = code ? code.match(/.{1,4}/g).join('-') : code;
    return res.json({pairing_code:pairing});
  }catch(e){
    try{ if(sockets[num]) sockets[num].end(undefined); }catch(err){}
    delete sockets[num];
    try{ fs.rmSync(authFolder(num),{recursive:true,force:true}); }catch(err){}
    return res.status(500).json({error:e.message||'Gagal pairing'});
  }
}
app.get('/',(req,res)=>res.json({status:'online'}));
app.post('/jadibot', handleJadibot);
app.post('/control/start', handleJadibot);
app.get('/qr/:num', async (req,res)=>{
  const key = req.headers['x-api-key'];
  if(key && key !== WA_API_KEY) return res.status(403).json({error:'Forbidden'});
  const num = normalizePhone(req.params.num);
  if(!num) return res.status(400).json({error:'Nomor tidak valid'});
  try{
    let sock = sockets[num];
    if(sock && sock.user) return res.json({connected:true});
    if(!sock) sock = await createSocket(num);
    for(let i=0;i<15;i++){
      if(qrStore[num]) break;
      if(sock.user) return res.json({connected:true});
      await new Promise(r=>setTimeout(r,1000));
    }
    if(sock.user) return res.json({connected:true});
    if(!qrStore[num]) return res.status(408).json({error:'QR belum siap, coba lagi'});
    const dataUrl = await QRCode.toDataURL(qrStore[num],{width:512,margin:2});
    res.setHeader('Content-Type','image/png');
    res.send(Buffer.from(dataUrl.split(',')[1],'base64'));
  }catch(e){ res.status(500).json({error:e.message}); }
});
app.get('/status/:num', async (req,res)=>{
  const num = normalizePhone(req.params.num);
  const sock = sockets[num];
  if(sock && sock.user) return res.json({connected:true,number:num});
  return res.json({connected:false,number:num});
});
app.listen(PORT,()=>console.log(`Server berjalan di port ${PORT}`));
