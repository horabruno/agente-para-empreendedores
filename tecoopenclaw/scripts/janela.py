#!/usr/bin/env python3
"""
janela.py — janela temporária para o agente conversar com números novos no WhatsApp.

Problema: com dmPolicy "pairing", quem o agente chamou primeiro não consegue responder,
porque o OpenClaw não pareia sozinho quem ele mesmo contatou. Abrir os DMs para todo mundo
resolveria, mas deixa qualquer número falar com um agente que tem acesso à máquina.

Solução: liberar só o número contatado, por tempo limitado.
  add <numero>   libera o número (formato +55DDDNUMERO) pelas horas configuradas
  prune          remove da lista quem venceu (rode de hora em hora por um serviço)
  list           mostra as janelas ativas

Edita apenas channels.whatsapp.allowFrom em ~/.openclaw/openclaw.json. O gateway recarrega
a config sozinho. Config opcional em janela_config.json, na mesma pasta:
  {"horas": 72, "permanentes": ["+5511999990000"]}
"permanentes" são números que o prune nunca remove (o do dono, por exemplo).
"""
import json, os, re, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.expanduser(os.environ.get('OPENCLAW_CONFIG_PATH', '~/.openclaw/openclaw.json'))
DB = os.path.join(HERE, 'janela.json')


def load(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return default


def load_cfg():
    if not os.path.exists(CFG):
        raise SystemExit(f'config não encontrada: {CFG}')
    try:
        with open(CFG) as f:
            return json.load(f)
    except Exception as e:
        raise SystemExit(f'não consegui ler {CFG} como JSON puro ({e}). '
                         'Se o arquivo tem comentários ou vírgula sobrando, este script não mexe nele.')


OPT = load(os.path.join(HERE, 'janela_config.json'), {})
TTL = float(OPT.get('horas', 72)) * 3600
PERM = set(OPT.get('permanentes', []))


def save_cfg(cfg):
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(CFG), prefix='.openclaw.json.')
    with os.fdopen(fd, 'w') as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
    os.chmod(tmp, 0o600)
    os.replace(tmp, CFG)


def save_db(db):
    with open(DB, 'w') as f:
        json.dump(db, f)


def norm(n):
    n = re.sub(r'[^\d+]', '', n)
    if not n.startswith('+'):
        n = '+' + n
    if not re.fullmatch(r'\+\d{10,15}', n):
        raise SystemExit(f'número inválido: {n}')
    return n


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'list'
    db = load(DB, {})
    cfg = load_cfg()
    allow = cfg.setdefault('channels', {}).setdefault('whatsapp', {}).setdefault('allowFrom', [])

    if cmd == 'add':
        if len(sys.argv) < 3:
            raise SystemExit('uso: janela.py add +55DDDNUMERO')
        n = norm(sys.argv[2])
        if n in allow and n not in db:
            # já estava liberado por outro caminho (dono, pareamento): não vira janela, senão o prune o removeria
            print(f'{n} já está liberado de forma permanente; nada a fazer')
            return
        db[n] = time.time() + TTL
        if n not in allow:
            allow.append(n)
            save_cfg(cfg)
        save_db(db)
        print(f'OK {n} liberado até {time.strftime("%d/%m %H:%M", time.localtime(db[n]))}')
    elif cmd == 'prune':
        now = time.time()
        vencidos = [n for n, t in db.items() if t < now]
        mudou = False
        for n in vencidos:
            db.pop(n, None)
            if n in allow and n not in PERM:
                allow.remove(n)
                mudou = True
        if mudou:
            save_cfg(cfg)
        save_db(db)
        print('removidos:', vencidos or 'nenhum')
    else:
        for n, t in sorted(db.items(), key=lambda x: x[1]):
            print(n, 'até', time.strftime('%d/%m %H:%M', time.localtime(t)))
        print('allowFrom:', allow)


if __name__ == '__main__':
    main()
