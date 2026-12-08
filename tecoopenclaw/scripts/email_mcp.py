#!/usr/bin/env python3
"""
Servidor MCP de email (IMAP/SMTP) para um agente de IA.
Credenciais só por variáveis de ambiente: IMAP_HOST, IMAP_PORT, IMAP_USER, IMAP_PASSWORD,
SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD. Nada de senha neste arquivo.
Testado com iCloud (senha de app). Só biblioteca padrão do Python.
Protocolo: MCP stdio (JSON-RPC 2.0)
"""

import sys
import os
import json
import imaplib
import re
import ssl
import smtplib
import email
import traceback
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import decode_header
import io

# CRÍTICO: desativar buffering do stdout para MCP funcionar
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', line_buffering=True)
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', line_buffering=True)

# Configurações de email (via variáveis de ambiente)
IMAP_HOST = os.environ.get("IMAP_HOST", "imap.mail.me.com")
IMAP_PORT = int(os.environ.get("IMAP_PORT", "993"))
IMAP_USER = os.environ.get("IMAP_USER", "")
IMAP_PASSWORD = os.environ.get("IMAP_PASSWORD", "")

SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.mail.me.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", IMAP_USER)
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")


def decode_str(s):
    """Decodifica strings de cabeçalho de email."""
    if s is None:
        return ""
    decoded_parts = decode_header(s)
    result = []
    for part, charset in decoded_parts:
        if isinstance(part, bytes):
            try:
                result.append(part.decode(charset or 'utf-8', errors='replace'))
            except Exception:
                result.append(part.decode('latin-1', errors='replace'))
        else:
            result.append(str(part))
    return " ".join(result)


def ler_emails(quantidade=10, apenas_nao_lidos=False):
    """Lê emails da caixa de entrada via IMAP."""
    try:
        mail = imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT, ssl_context=ssl.create_default_context())
        mail.login(IMAP_USER, IMAP_PASSWORD)
        mail.select("INBOX")

        criterio = "UNSEEN" if apenas_nao_lidos else "ALL"
        status, mensagens = mail.search(None, criterio)

        if status != "OK":
            mail.logout()
            return {"erro": "Falha ao buscar emails"}

        ids = mensagens[0].split()
        ids_recentes = ids[-quantidade:] if len(ids) > quantidade else ids
        ids_recentes = list(reversed(ids_recentes))

        emails = []
        for eid in ids_recentes:
            # Garante que eid é bytes/string compatível com fetch
            eid_str = eid.decode() if isinstance(eid, bytes) else str(eid)
            status, dados = mail.fetch(eid_str, "(BODY.PEEK[])")  # PEEK: lê sem marcar como lido
            if status != "OK":
                continue

            # Debug: captura estrutura do retorno do iCloud
            debug_info = []
            for i, item in enumerate(dados):
                if isinstance(item, tuple):
                    debug_info.append(f"item[{i}]=tuple, len(item[1])={len(item[1]) if isinstance(item[1], bytes) else type(item[1])}")
                elif isinstance(item, bytes):
                    debug_info.append(f"item[{i}]=bytes, len={len(item)}, preview={item[:80]}")
                else:
                    debug_info.append(f"item[{i}]={type(item)}, val={str(item)[:80]}")

            # Encontra os bytes do email — o iCloud pode retornar tuple ou bytes direto
            raw_email = None
            for item in dados:
                if isinstance(item, tuple) and isinstance(item[1], bytes):
                    raw_email = item[1]
                    break
                elif isinstance(item, bytes) and len(item) > 100:
                    raw_email = item
                    break

            if raw_email is None:
                emails.append({"id": eid_str, "debug": debug_info})
                continue

            msg = email.message_from_bytes(raw_email)
            assunto = decode_str(msg.get("Subject", ""))
            remetente = decode_str(msg.get("From", ""))
            data = msg.get("Date", "")

            corpo = ""
            if msg.is_multipart():
                for parte in msg.walk():
                    if parte.get_content_type() == "text/plain":
                        try:
                            corpo = parte.get_payload(decode=True).decode('utf-8', errors='replace')
                        except Exception:
                            corpo = str(parte.get_payload())
                        break
            else:
                try:
                    corpo = msg.get_payload(decode=True).decode('utf-8', errors='replace')
                except Exception:
                    corpo = str(msg.get_payload())

            if not corpo.strip():
                # email só em HTML: tira as tags para o agente ter algo legível
                for parte in (msg.walk() if msg.is_multipart() else [msg]):
                    if parte.get_content_type() == "text/html":
                        try:
                            html = parte.get_payload(decode=True).decode('utf-8', errors='replace')
                        except Exception:
                            html = str(parte.get_payload())
                        html = re.sub(r'(?is)<(script|style).*?</\1>', ' ', html)
                        corpo = "[convertido de HTML] " + re.sub(r'\s+', ' ', re.sub(r'(?s)<[^>]+>', ' ', html)).strip()
                        break

            emails.append({
                "id": eid_str,
                "assunto": assunto,
                "de": remetente,
                "data": data,
                "corpo": corpo[:500] + ("..." if len(corpo) > 500 else "")
            })

        # Contar não lidos
        status2, nao_lidos = mail.search(None, "UNSEEN")
        total_nao_lidos = len(nao_lidos[0].split()) if status2 == "OK" and nao_lidos[0] else 0

        mail.logout()
        return {
            "emails": emails,
            "total_encontrados": len(ids),
            "nao_lidos": total_nao_lidos
        }

    except Exception as e:
        return {"erro": str(e), "traceback": traceback.format_exc()}


def enviar_email(para, assunto, corpo):
    """Envia email via SMTP. Detecta HTML automaticamente."""
    try:
        msg = MIMEMultipart("alternative")
        msg["From"] = SMTP_USER
        msg["To"] = para
        msg["Subject"] = assunto
        tipo = "html" if corpo.strip().startswith("<") else "plain"
        msg.attach(MIMEText(corpo, tipo, "utf-8"))

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as servidor:
            servidor.starttls(context=ssl.create_default_context())
            servidor.login(SMTP_USER, SMTP_PASSWORD)
            servidor.send_message(msg)

        return {"status": "enviado", "para": para, "assunto": assunto}

    except Exception as e:
        return {"erro": str(e)}


def send_response(response_obj):
    """Envia resposta JSON-RPC para stdout com flush garantido."""
    line = json.dumps(response_obj, ensure_ascii=False)
    sys.stdout.write(line + "\n")
    sys.stdout.flush()


def handle_request(request):
    """Processa uma requisição MCP e retorna a resposta."""
    method = request.get("method", "")
    req_id = request.get("id")
    params = request.get("params", {})

    # initialize
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {
                    "name": "email-agente",
                    "version": "2.0.0"
                }
            }
        }

    # notifications/initialized (sem resposta necessária)
    if method == "notifications/initialized":
        return None

    # tools/list
    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "tools": [
                    {
                        "name": "ler_emails",
                        "description": f"Lê emails da caixa de entrada de {IMAP_USER}",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "quantidade": {
                                    "type": "integer",
                                    "description": "Número de emails a ler (padrão: 10)",
                                    "default": 10
                                },
                                "apenas_nao_lidos": {
                                    "type": "boolean",
                                    "description": "Se true, busca apenas emails não lidos",
                                    "default": False
                                }
                            }
                        }
                    },
                    {
                        "name": "enviar_email",
                        "description": f"Envia um email a partir de {SMTP_USER}",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "para": {
                                    "type": "string",
                                    "description": "Endereço de email do destinatário"
                                },
                                "assunto": {
                                    "type": "string",
                                    "description": "Assunto do email"
                                },
                                "corpo": {
                                    "type": "string",
                                    "description": "Corpo do email em texto simples"
                                }
                            },
                            "required": ["para", "assunto", "corpo"]
                        }
                    }
                ]
            }
        }

    # tools/call
    if method == "tools/call":
        tool_name = params.get("name", "")
        arguments = params.get("arguments", {})

        if tool_name == "ler_emails":
            quantidade = arguments.get("quantidade", 10)
            apenas_nao_lidos = arguments.get("apenas_nao_lidos", False)
            resultado = ler_emails(quantidade, apenas_nao_lidos)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(resultado, ensure_ascii=False, indent=2)
                        }
                    ]
                }
            }

        elif tool_name == "enviar_email":
            para = arguments.get("para", "")
            assunto = arguments.get("assunto", "")
            corpo = arguments.get("corpo", "")
            resultado = enviar_email(para, assunto, corpo)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(resultado, ensure_ascii=False, indent=2)
                        }
                    ]
                }
            }

        else:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Ferramenta desconhecida: {tool_name}"}
            }

    # Método desconhecido
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Método desconhecido: {method}"}
    }


def main():
    """Loop principal do servidor MCP."""
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
            response = handle_request(request)
            if response is not None:
                send_response(response)
        except json.JSONDecodeError as e:
            send_response({
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {str(e)}"}
            })
        except Exception as e:
            send_response({
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32603, "message": f"Internal error: {str(e)}"}
            })


if __name__ == "__main__":
    main()
