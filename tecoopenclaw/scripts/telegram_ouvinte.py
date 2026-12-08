#!/usr/bin/env python3
"""
telegram_ouvinte.py — ouvinte genérico do Telegram (usa uma conta de PESSOA, a do chip do agente).
Lê conversas escolhidas, filtra por palavras e avisa o dono (WhatsApp pelo OpenClaw + Telegram pelo bot).
Roda fora da IA: não gasta tokens. Config em ouvinte_config.json (ver ouvinte_config.exemplo.json).

Regras em ouvinte_config.json -> "regras": lista de objetos:
  {
    "nome":   "rótulo que aparece no aviso",
    "chats":  ["username_do_bot_ou_canal", ...],   # sem @
    "todas":  ["palavra", ...],    # opcional: TODAS precisam aparecer
    "alguma": ["palavra", ...],    # opcional: pelo menos UMA precisa aparecer
    "nenhuma":["palavra", ...],    # opcional: se aparecer, ignora
    "cortar_em": "texto"           # opcional: corta a mensagem a partir desse trecho (ex.: rodapé de propaganda)
  }
Comparação sem diferenciar maiúsculas. Regra sem "todas"/"alguma" = avisa tudo daquele chat.

Modos:
  --login / --listar   lista as conversas da conta (pra achar o username)
  --historico          últimas 10 mensagens de cada chat vigiado (pra calibrar)
  --testar "texto"     mostra quais regras o texto dispararia (não envia nada)
  (sem args)           serviço: escuta e avisa. Sem regras, encerra sem erro.
"""
import asyncio, json, os, re, shutil, subprocess, sys, time, urllib.parse, urllib.request
from telethon import TelegramClient, events

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, 'ouvinte_config.json')))
LOG = os.path.join(HERE, 'ouvinte.log')
SESSION = os.path.join(HERE, 'ouvinte')
OPENCLAW = shutil.which('openclaw') or os.path.expanduser('~/.npm-global/bin/openclaw')
OC_CFG = os.path.expanduser('~/.openclaw/openclaw.json')
REGRAS = CFG.get('regras', [])

def log(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(LOG, 'a') as f: f.write(line + '\n')

def bot_token():
    try:
        t = json.load(open(OC_CFG)).get('channels', {}).get('telegram', {})
        return t.get('botToken') or t.get('accounts', {}).get('default', {}).get('botToken')
    except Exception: return None

def notify(text):
    env = {**os.environ, 'PATH': '/usr/local/bin:' + os.path.expanduser('~/.npm-global/bin') + ':' + os.environ.get('PATH', '')}
    try:
        r = subprocess.run([OPENCLAW, 'message', 'send', '--channel', 'whatsapp', '--target', CFG['notify_whatsapp'], '-m', text],
                           capture_output=True, text=True, timeout=60, env=env)
        log(f"whatsapp -> rc={r.returncode} {(r.stdout or r.stderr).strip()[-100:]}")
    except Exception as e: log(f"whatsapp ERRO {e}")
    tok = bot_token()
    if tok and CFG.get('notify_telegram_chat'):
        try:
            data = urllib.parse.urlencode({'chat_id': CFG['notify_telegram_chat'], 'text': text}).encode()
            urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/sendMessage", data=data, timeout=20).read()
            log("telegram -> ok")
        except Exception as e: log(f"telegram ERRO {e}")

def regras_que_batem(text, chat_username=None):
    t = text.lower(); out = []
    for r in REGRAS:
        chats = [c.lstrip('@').lower() for c in r.get('chats', [])]
        if chat_username is not None and chats and (chat_username or '').lower() not in chats: continue
        if any(k.lower() in t for k in r.get('nenhuma', [])): continue
        if r.get('todas') and not all(k.lower() in t for k in r['todas']): continue
        if r.get('alguma') and not any(k.lower() in t for k in r['alguma']): continue
        out.append(r)
    return out

_recent = {}
def duplicada(text):
    key = re.sub(r'\s+', ' ', text.lower())[:200]; now = time.time()
    for k, ts in list(_recent.items()):
        if now - ts > CFG.get('dedupe_minutes', 20) * 60: _recent.pop(k)
    if key in _recent: return True
    _recent[key] = now; return False

async def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ''
    if mode == '--testar':
        txt = sys.argv[2] if len(sys.argv) > 2 else ''
        hits = regras_que_batem(txt)
        print('dispara:', [r.get('nome') for r in hits] or 'nenhuma regra'); return
    if not mode and not REGRAS:
        log('sem regras em ouvinte_config.json — nada a vigiar, encerrando.'); return
    if mode != '--login' and not os.path.exists(SESSION + '.session'):
        # sem login não dá para pedir o código dentro de um serviço; sair limpo evita tentativas repetidas no Telegram
        log('sem sessão do Telegram. Rode uma vez à mão: telegram_ouvinte.py --login'); return
    client = TelegramClient(SESSION, CFG['api_id'], CFG['api_hash'])
    await client.start(phone=CFG['phone'])
    me = await client.get_me(); log(f"logado como {me.first_name}")
    try: os.chmod(SESSION + '.session', 0o600)
    except OSError: pass
    if mode in ('--login', '--listar'):
        print('\nConversas:')
        async for d in client.iter_dialogs(limit=60):
            e = d.entity; tag = 'BOT' if getattr(e, 'bot', False) else ('grupo/canal' if d.is_group or d.is_channel else 'pessoa')
            print(f"  [{tag}] {d.name!r} @{getattr(e,'username',None)} id={d.id}")
        return
    nomes = sorted({c.lstrip('@').lower() for r in REGRAS for c in r.get('chats', [])})
    ents = []
    for w in nomes:
        try: ents.append(await client.get_entity(w)); log(f"vigiando @{w}")
        except Exception as e: log(f"não achei @{w}: {e}")
    if mode == '--historico':
        for e in ents:
            async for m in client.iter_messages(e, limit=10): print('-----', m.date, '\n', (m.text or '')[:600])
        return
    if not ents: log('nenhum chat válido nas regras, encerrando.'); return
    @client.on(events.NewMessage(chats=ents))
    async def handler(ev):
        text = ev.raw_text or ''; user = getattr(ev.chat, 'username', None)
        hits = regras_que_batem(text, user)
        if not hits: return
        if duplicada(text): log('duplicada, ignorando'); return
        for r in hits:
            corpo = text.split(r['cortar_em'])[0].strip() if r.get('cortar_em') else text.strip()
            log(f"REGRA {r.get('nome')} bateu em @{user}: {corpo[:120].replace(chr(10),' ')}")
            notify(f"🚨 {r.get('nome','Alerta')} (@{user})\n\n{corpo[:900]}")
    log(f"ouvindo… {len(REGRAS)} regra(s)")
    await client.run_until_disconnected()

if __name__ == '__main__':
    asyncio.run(main())
