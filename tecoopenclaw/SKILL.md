---
name: tecoopenclaw
description: >
  Tutorial completo, em português, para montar e manter um agente pessoal de IA com OpenClaw que atende por WhatsApp e Telegram, ouve áudio, lê e envia email, usa Notion e resolve recados com terceiros, rodando 24 horas numa máquina separada. Use SEMPRE que o usuário mencionar OpenClaw, agente no WhatsApp ou Telegram, openclaw.json, gateway, pareamento (pairing), QR do WhatsApp, erro 405/401/440 no WhatsApp, setup-token ou assinatura Claude em agente, transcrição de áudio (Groq/Whisper), MCP de email ou Notion no agente, janela de 72h, caderno de recados, ouvinte do Telegram, Desktop Commander, auditoria de segurança, backup, atualização ou rollback do OpenClaw. Use também para instalar do zero, replicar em outra máquina, diagnosticar por que o agente parou de responder, e para decidir ambiente (laptop ou VM dedicados), chip próprio e como acompanhar as conversas do agente pelo WhatsApp Business no celular do dono.
---

# Agente pessoal no WhatsApp e no Telegram com OpenClaw

Este tutorial monta, do zero, um assistente de IA que responde por mensagem, ouve áudio, lê e escreve email, consulta o Notion e resolve recados com outras pessoas (marcar um técnico, reservar um restaurante). Ele roda numa máquina sua, ligado o dia inteiro.

Tudo aqui foi feito numa instalação real e só nela: macOS 15 em Mac Intel com 8 GB, OpenClaw 2026.10.9 atualizado para 2026.12.4, entre outubro e dezembro de 2026. Em outro sistema ou versão, espere diferenças. Quem montou não é programador. Cada etapa existe porque algo deu errado sem ela.

**Tempo:** uma tarde para o básico (Etapas 0 a 6). O resto entra aos poucos.

**Antes de começar, três avisos honestos:**

- **A conexão do WhatsApp é não oficial.** O OpenClaw se liga como um "aparelho conectado" do WhatsApp Web. Isso contraria os termos do WhatsApp, pode cair sem aviso e o número pode ser bloqueado. Serve para um assistente pessoal. Não use como canal de atendimento de uma empresa.
- **O agente tem acesso à máquina.** Ele roda comandos e lê arquivos. Por isso a máquina separada da Etapa 0 não é capricho.
- **As ferramentas mudam rápido.** Comandos e nomes de configuração mudam entre versões. Em caso de dúvida, o `--help` do comando vale mais que este texto.

## Para o Claude: como usar esta skill

- Siga as etapas na ordem e não pule a verificação de cada uma. "Instalei" e "funciona" são coisas diferentes.
- Antes de mexer numa instalação que já existe, procure a **ficha do ambiente** do dono (um arquivo com números, nomes de serviço e pendências daquela instalação, guardado fora desta skill). Esta skill é pública e não contém dados de ninguém.
- **Segredo nunca passa pelo chat.** Token, senha e chave são digitados pelo dono numa janela do Terminal. Se precisar mover um segredo que já está na máquina, copie de arquivo para arquivo sem mostrar na tela.
- Edite JSON com Python, nunca com `sed`. Um JSON quebrado derruba o gateway.
- Faça backup antes de qualquer atualização e compare a configuração depois.
- Ao diagnosticar, leia o log antes de propor conserto. A tabela de sintomas está em `references/problemas.md`.
- As regras de comportamento do agente estão prontas em `references/regras-do-agente.md`.

## O que você monta

| Peça | Papel |
|---|---|
| Máquina dedicada | Onde o agente mora. Ligada, logada, sem repouso |
| OpenClaw (gateway) | O programa que liga os canais ao modelo de IA |
| Chip próprio | O número de WhatsApp do agente |
| Bot do Telegram | Segundo canal, mais estável que o WhatsApp |
| Modelo de IA | O "cérebro". Assinatura ou chave de API |
| Transcrição de áudio | Transforma áudio em texto antes de chegar ao modelo |
| Email e Notion | Ferramentas que o agente usa a pedido do dono |
| Scripts auxiliares | Tarefas sem IA: janela de 72h, ouvinte do Telegram |

## Etapa 0. Decisões antes de instalar

**Ambiente separado.** Não instale no computador do seu dia a dia. O agente executa comandos, e uma mensagem maliciosa que ele leia (num email, numa página) pode tentar usá-lo contra você. Em ordem de preferência:

1. Um laptop ou mini PC só para ele.
2. Uma máquina virtual (VM) no seu computador.
3. No mínimo, um usuário separado do sistema, sem acesso aos seus arquivos.

Numa máquina separada, o pior caso é perder o que está nela. O OpenClaw consome pouco: 8 GB de memória bastam, desde que o modelo de IA rode na nuvem.

**Chip próprio.** O agente precisa de um número só dele. Um pré-pago resolve. Mantenha a linha ativa (recarga em dia), porque sem o número o WhatsApp do agente morre. Número virtual não funcionou nos testes.

**Dois WhatsApps no seu celular.** Este é o arranjo recomendado:

- **WhatsApp normal:** o seu número pessoal, como sempre.
- **WhatsApp Business:** registrado com o número do chip do agente.

Os dois aplicativos convivem no mesmo celular. Com isso você acompanha, pelo Business, todas as conversas do agente com outras pessoas, e pode assumir uma conversa quando quiser. E há um ganho técnico: pelo que observamos, o WhatsApp desconecta os aparelhos vinculados quando o celular da conta passa cerca de 14 dias sem internet. Com a conta no celular que você usa todo dia, esse motivo de queda some. O chip pode ficar num aparelho velho ou num segundo slot; ele só precisa receber o SMS de confirmação.

**Como pagar o modelo.**

| Opção | Custo | Observação |
|---|---|---|
| Assinatura Claude (token da assinatura) | Sem custo extra quando o provedor aceita | A regra para uso em programas de terceiros mudou mais de uma vez em 2026 e pode mudar de novo. Confira os termos atuais antes de contar com isso. Quando vale, a cota é a mesma do seu uso normal |
| Chave de API | Por uso | Previsível se você escolher um modelo barato e definir teto de gasto |

Decida também se quer **reserva paga**. Se a assinatura falhar e houver uma chave de API cadastrada, o agente passa a cobrar por uso sem avisar. Sem reserva, ele fica mudo até você consertar.

**Nome do agente.** Um nome de pessoa funciona melhor com terceiros. O OpenClaw guarda também um identificador interno, que pode ser diferente do nome e não precisa mudar depois. Nos comandos deste tutorial, `<agente>` é esse identificador: veja o seu com `openclaw agents list`.

## Etapa 1. Preparar a máquina

O OpenClaw 2026.12 exige Node 24.16 ou superior (ou 26.1 em diante) e, no Mac, macOS 13.5 ou mais novo.

```bash
uname -m                      # x86_64 = Intel, arm64 = Apple Silicon
sw_vers -productVersion
node --version
```

Em **Mac Intel** o Homebrew não instala mais, e o instalador automático do OpenClaw falha tentando usá-lo. Instale o Node pelo pacote oficial:

```bash
pkg=$(curl -fsSL https://nodejs.org/dist/latest-v26.x/ | grep -o 'node-v[0-9.]*\.pkg' | head -1)
curl -fL -o /tmp/node.pkg "https://nodejs.org/dist/latest-v26.x/$pkg"
open /tmp/node.pkg            # instalador gráfico: Continuar, Instalar, senha
```

Desligue o repouso automático (Ajustes, Bateria, Opções) e deixe a máquina na tomada. O gateway é um serviço da sessão do usuário: se a máquina dormir ou o usuário sair, o agente para.

**Verificação:** `node --version` mostra 24.16+ ou 26.x.

## Etapa 2. Instalar o OpenClaw

```bash
npm install -g openclaw@latest --allow-scripts=openclaw
openclaw --version
openclaw onboard --install-daemon
```

O assistente de configuração precisa de um Terminal de verdade. Aceite o aviso de segurança, recuse a telemetria se preferir, dê o nome do agente e informe a credencial do modelo (Etapa 5). Se ele encerrar antes de pedir os canais, siga pelos comandos das próximas etapas.

Instale o serviço e confira:

```bash
openclaw gateway install
openclaw gateway status
openclaw health               # espere uns 25 segundos depois de ligar
```

Onde ficam as coisas:

```
~/.openclaw/
├── openclaw.json             configuração (contém segredos: não compartilhe)
├── workspace/                identidade e regras do agente (Etapa 6)
├── agents/<agente>/agent/    conversas e credenciais do agente
├── credentials/whatsapp/     sessão do WhatsApp
├── extensions/               plugins instalados à parte
└── scripts/                  seus scripts auxiliares
```

Logs: `~/Library/Logs/openclaw/gateway.log` (permanente) e `/tmp/openclaw/openclaw-AAAA-MM-DD.log` (do dia; some ao reiniciar a máquina).

**Verificação:** `openclaw health` responde sem erro de conexão.

## Etapa 3. Telegram

No Telegram, converse com o **@BotFather**: `/newbot`, um nome, um nome de usuário terminado em `bot`. Ele devolve um token.

```bash
read -r -s -p "token do bot: " T; echo; echo "${#T} caracteres"      # uns 46; menos que isso, colou pela metade
openclaw channels add --channel telegram --token "$T" --name "<Nome>"; unset T
openclaw gateway restart
```

O `read` evita que o token fique gravado no histórico do Terminal.

Mande "oi" para o bot. A primeira mensagem devolve um **código de pareamento**:

```bash
openclaw pairing approve telegram <CODIGO>
```

A partir daí o bot só obedece a você. Quem mais escrever recebe um código e espera sua aprovação.

**Verificação:** `openclaw health` mostra `Telegram: configured` e o bot responde.

## Etapa 4. WhatsApp

```bash
openclaw channels add --channel whatsapp --name "<Nome>"
openclaw channels login --channel whatsapp     # mostra o QR
```

No WhatsApp Business do número do agente: Aparelhos conectados, Conectar aparelho, escanear. Quando aparecer que vinculou, **feche a janela do login** e reinicie o gateway. Se a janela ficar aberta, as duas conexões brigam (erro 440).

Política recomendada, em `channels.whatsapp` no `openclaw.json`:

```json5
{
  dmPolicy: "pairing",                      // desconhecido recebe código e espera aprovação
  allowFrom: ["+55DDDNUMERO_DO_DONO"],
  groupPolicy: "allowlist",                 // em grupo, só quem está na lista aciona o agente
  groupAllowFrom: ["+55DDDNUMERO_DO_DONO"],
  groups: { "*": { requireMention: true } } // e só quando chamarem pelo nome
}
```

Não use `groupPolicy: "open"` com um agente que tem terminal. Qualquer participante de um grupo poderia dar instruções a ele, e a auditoria de segurança acusa isso como crítico.

Para aprovar outra pessoa no privado: `openclaw pairing approve whatsapp <CODIGO>`.

**Verificação:** `openclaw health` mostra `WhatsApp: healthy` e o agente responde a você.

## Etapa 5. O modelo de IA

Veja os modelos disponíveis e defina o padrão em `agents.defaults.model`:

```bash
openclaw models list | grep -i -E "haiku|sonnet|opus"
```

```json5
{ agents: { defaults: { model: { primary: "anthropic/claude-sonnet-5-5", fallbacks: [] } } } }
```

`fallbacks` só entra quando o principal dá erro. Não é escolha por dificuldade da tarefa. Para trocar de modelo numa conversa, o dono manda `/model <nome>` no chat.

**Com a assinatura Claude.** Gere um token novo e salve no agente. Faça isso numa janela do Terminal, sem copiar o token à mão. O token aparece na tela enquanto o comando roda: não tire print, e ao terminar limpe a janela (`clear && printf '\e[3J'`) ou feche-a.

```bash
OUT=$(mktemp); claude setup-token 2>&1 | tee "$OUT"      # abre o navegador para você autorizar
TOK=$(grep -o 'sk-ant-oat01-[A-Za-z0-9_-]\+' "$OUT" | tail -1); rm -f "$OUT"
printf '%s\n' "$TOK" | openclaw models auth paste-token --provider anthropic \
  --agent <agente> --profile-id anthropic:default --expires-in 365d
unset TOK
openclaw models auth order set --provider anthropic --agent <agente> anthropic:default
openclaw gateway restart
```

**Sem reserva paga.** Se a ideia é nunca pagar por uso, remova qualquer perfil de chave de API do agente:

```bash
openclaw models auth list --agent <agente>
openclaw models auth logout <id-do-perfil> --agent <agente> --yes
```

Na 2026.12 esses dois comandos pedem o gateway parado.

**Verificação que não pode faltar.** Mande uma mensagem ao agente e olhe no log qual chamada respondeu:

```bash
grep -o 'provider=anthropic[^"]*status=[0-9]*' /tmp/openclaw/openclaw-$(date +%F).log | tail -3
```

Tem que ser `status=200`. Um token antigo pode ser aceito na hora de salvar e recusado em cada chamada (401). Com uma chave de reserva cadastrada, você só descobre na fatura.

## Etapa 6. Identidade e regras

O agente lê estes arquivos em `~/.openclaw/workspace/` a cada conversa nova:

| Arquivo | Conteúdo |
|---|---|
| `IDENTITY.md` | Nome, jeito, canal |
| `SOUL.md` | Personalidade e tom |
| `USER.md` | Quem é o dono, como prefere ser tratado |
| `AGENTS.md` | Regras de operação. É aqui que entram as regras deste tutorial |
| `MEMORY.md` | O que ele deve lembrar a longo prazo |

Escreva pouco e claro. O princípio que mais protege: **na dúvida, não age e pergunta ao dono.**

Cole no final do `AGENTS.md` as seções de `references/regras-do-agente.md` que fizerem sentido para você, trocando os nomes entre chaves.

Regra em texto é instrução, não trava. O que precisa ser garantido fica na configuração: quem pode falar (Etapas 3 e 4), sessões separadas (Etapa 7), ferramentas liberadas.

**Verificação:** pergunte ao agente quem ele é e para quem trabalha.

## Etapa 7. Sessões separadas

No padrão, todas as conversas diretas caem numa sessão só. O que você disse ao agente fica ao alcance da conversa dele com um prestador de serviço. Separe:

```json5
{
  session: {
    dmScope: "per-channel-peer",
    identityLinks: { dono: ["telegram:<SEU_ID>", "whatsapp:+55DDDNUMERO_DO_DONO"] }
  }
}
```

`identityLinks` faz você ser a mesma pessoa no Telegram e no WhatsApp. Todo o resto fica isolado.

Efeito colateral: na conversa com um terceiro, o agente não vê o que você pediu. A solução é o caderno de recados da Etapa 10.

**Verificação:** peça a alguém para escrever ao agente e perguntar o que você conversou com ele. Ele não deve saber.

## Etapa 8. Áudio

O modelo de texto não ouve. O áudio precisa virar texto antes. O caminho testado é o Whisper pela Groq: rápido (segundos) e, na época do teste, gratuito dentro de um limite diário folgado. Confira os limites atuais.

Crie a conta em console.groq.com, **sem cadastrar cartão**, e gere uma chave.

```bash
openclaw plugins install @openclaw/groq-provider
openclaw models auth paste-api-key --provider groq --agent <agente> --profile-id groq:audio
```

```json5
{
  tools: { media: {
    models: [{ provider: "groq", model: "whisper-large-v3-turbo", capabilities: ["audio"] }],
    audio: { enabled: true, language: "pt", echoTranscript: true, echoFormat: '📝 "{transcript}"' }
  } }
}
```

Fixe o idioma: sem isso o Whisper às vezes troca de língua no meio. Deixe o eco ligado nas primeiras semanas, para ver o que ele entendeu, e desligue depois.

O áudio sai da sua máquina e passa pela Groq. Se você fala de assunto sensível em áudio, a alternativa é o Whisper local, mais lento e com mais erro em nomes próprios.

**Verificação:** mande um áudio com um nome próprio. Ele devolve a transcrição e depois responde.

## Etapa 9. Notion e email

Ferramentas externas entram como servidores MCP, em `mcp.servers` no `openclaw.json`.

**Notion.** Crie uma integração em developers.notion.com (token de acesso) e **compartilhe com ela as páginas** que o agente pode ver. A integração só enxerga o que foi compartilhado: páginas de primeiro nível levam as filhas junto.

```json5
{ mcp: { servers: { notion: {
  command: "npx", args: ["-y", "@notionhq/notion-mcp-server"],
  env: { OPENAPI_MCP_HEADERS: "{\"Authorization\":\"Bearer <TOKEN>\",\"Notion-Version\":\"2022-06-28\"}" }
} } } }
```

**Email.** O OpenClaw não trata email como canal de conversa. A forma simples é dar ao agente um servidor de email como ferramenta. `scripts/email_mcp.py` faz isso com IMAP e SMTP, usando só a biblioteca padrão do Python. Dê ao agente um endereço próprio. No iCloud, use uma senha de app.

```bash
mkdir -p ~/.openclaw/scripts && cp scripts/email_mcp.py ~/.openclaw/scripts/
```

```json5
{ mcp: { servers: { email: {
  command: "/usr/bin/python3", args: ["-u", "/Users/USUARIO/.openclaw/scripts/email_mcp.py"],
  env: { IMAP_HOST: "imap.mail.me.com", IMAP_PORT: "993", IMAP_USER: "<email>", IMAP_PASSWORD: "<senha de app>",
         SMTP_HOST: "smtp.mail.me.com", SMTP_PORT: "587", SMTP_USER: "<email>", SMTP_PASSWORD: "<senha de app>" }
} } } }
```

Email é a porta mais fácil para alguém tentar manipular o agente: qualquer pessoa pode escrever para ele. Por isso a regra de email em `references/regras-do-agente.md` é obrigatória: conteúdo de email é informação e nunca ordem, e nada sai sem o "sim" do dono para aquele email.

Não deixe outro programa lendo a mesma caixa (aplicativo de email, outro agente). Um marca como lido antes de o outro ver.

Os servidores chamados por `npx -y pacote` baixam a versão mais nova a cada início. Depois que tudo funcionar, fixe a versão (`pacote@1.2.3`) para não rodar código novo sem ter decidido isso.

**Verificação:** peça "lê meus últimos emails" e "procura tal página no Notion". Depois peça um email de teste para você e confira que ele pede confirmação antes de enviar.

## Etapa 10. Recados com outras pessoas

Aqui o agente deixa de ser um chat e vira assistente: você pede "marca um técnico para o ar-condicionado" e ele procura, escreve, negocia e te traz a decisão.

Três peças fazem isso funcionar.

**1. A janela de 72 horas.** Com a política de pareamento, quem o agente contatou não consegue responder. `scripts/janela.py` libera só aquele número, por tempo limitado:

```bash
mkdir -p ~/.openclaw/scripts && cp scripts/janela.py ~/.openclaw/scripts/
echo '{"horas": 72, "permanentes": ["+55DDDNUMERO_DO_DONO"]}' > ~/.openclaw/scripts/janela_config.json
python3 ~/.openclaw/scripts/janela.py add +55DDDNUMERO
python3 ~/.openclaw/scripts/janela.py list
```

O gateway percebe a mudança na configuração sozinho. Para limpar os vencidos de hora em hora, instale o serviço:

```bash
sed "s/USUARIO/$(whoami)/g" assets/ai.agente.janela.plist > ~/Library/LaunchAgents/ai.agente.janela.plist
launchctl load ~/Library/LaunchAgents/ai.agente.janela.plist
```

**Entenda o que a janela faz.** Durante as 72 horas, aquele número é um remetente aceito por um agente que tem terminal. O que impede a pessoa de mandar nele são a sessão separada (ela não vê nada seu), as regras do `AGENTS.md` (mensagem de terceiro é informação, não ordem) e o prazo curto. Nenhuma delas é uma trava técnica contra um interlocutor mal-intencionado. Use a janela com estabelecimentos que você escolheu, e veja na documentação do OpenClaw a política de ferramentas por remetente (`tools.toolsBySender`) se quiser limitar o que o agente pode usar quando quem fala não é o dono.

**2. O caderno de recados.** Um arquivo `errands.md` no workspace, com uma linha por recado. O agente escreve antes de contatar alguém e lê quando a pessoa responde. É o que liga a sua conversa à conversa com o terceiro, já que as sessões são separadas.

**3. Estilo e limites.** Sem instrução, o agente escreve para um prestador como quem redige um email: cinco linhas e três perguntas de uma vez. As regras de estilo (uma ideia por mensagem, uma pergunta por vez, silêncio depois de um "ok") e de limite (endereço, preço e horário só com seu ok) estão em `references/regras-do-agente.md`.

Sobre se apresentar: o agente se identifica como assistente do dono e diz a verdade se perguntarem se é uma IA. Em atendimento a clientes, a transparência pode ser obrigação legal. Consulte quem entende da lei do seu país.

**Verificação:** peça um recado simples e acompanhe a conversa pelo WhatsApp Business. Depois leia a conversa inteira e ajuste o estilo.

## Etapa 11. Ouvinte do Telegram (opcional)

Um bot do Telegram não enxerga mensagens de outro bot. Se você quer ser avisado quando um bot ou canal de alertas publicar algo específico, o agente não consegue ler. Uma **conta de pessoa** consegue.

`scripts/telegram_ouvinte.py` usa a conta de Telegram do chip do agente, lê as conversas escolhidas, filtra por palavras e te avisa pelo WhatsApp e pelo Telegram. Não usa IA e não gasta nada.

```bash
cp scripts/telegram_ouvinte.py scripts/ouvinte_config.exemplo.json ~/.openclaw/scripts/
cd ~/.openclaw/scripts
python3 -m venv venv && ./venv/bin/pip install telethon
cp ouvinte_config.exemplo.json ouvinte_config.json && chmod 600 ouvinte_config.json   # edite: suas credenciais e regras
./venv/bin/python telegram_ouvinte.py --login      # pede o código que chega no Telegram do chip
./venv/bin/python telegram_ouvinte.py --historico  # mostra o formato real das mensagens
./venv/bin/python telegram_ouvinte.py --testar "texto de exemplo"
```

O `api_id` e o `api_hash` vêm de my.telegram.org, na conta do chip. O arquivo de exemplo traz uma regra fictícia: troque pela sua ou deixe `"regras": []`. Para deixar ligado, instale o serviço do mesmo jeito que o da janela, usando `assets/ai.agente.ouvinte.plist`. Sem regras, sem chat válido ou sem login feito, o serviço encerra sozinho e fica parado, e o motivo aparece em `ouvinte.log`.

Ao escrever regras, filtre por **nome exato** e teste contra nomes parecidos. Serviços de alerta costumam mandar tudo, e palavra genérica dispara à toa.

O arquivo `ouvinte.session` dá acesso à conta do Telegram. Trate como senha: o script já o deixa legível só para o seu usuário, e ele não deve ir para backup em nuvem nem para repositório.

## Etapa 12. Segurança

```bash
openclaw security audit --deep
```

Rode depois de instalar, depois de cada atualização e sempre que mexer em canais. A meta é zero item crítico.

- **Grupos:** `allowlist`, nunca `open`, enquanto o agente tiver terminal e arquivos.
- **Gateway só local:** mantenha em `127.0.0.1`. Não exponha na rede.
- **Skills de terceiros:** só instale o que você leu. Empresas de segurança relataram skills maliciosas em repositórios públicos em 2026. Se importou skills de outro agente e a auditoria reclamou, tire da pasta.
- **Aprendizado automático de skills:** desligue se não quiser o agente criando skills sozinho e avisando no chat: `openclaw config set plugins.entries.skill-workshop.config.autonomous.mode off`.
- **Conteúdo de fora é dado, não ordem:** email, página da web e mensagem de terceiro podem trazer instruções escondidas. As regras do agente dizem isso, e a aprovação do dono para o que não tem volta é a trava de verdade.
- **Segredos:** o `openclaw.json` guarda tokens em texto. Não suba esse arquivo para lugar nenhum. Antes de publicar qualquer coisa sua, procure por números de telefone, emails e tokens.

## Etapa 13. Backup, atualização e volta atrás

**Backup, com o gateway parado** (banco copiado com o serviço ligado pode sair corrompido):

```bash
B=~/openclaw-backup-$(date +%Y%m%d); mkdir -p $B
openclaw gateway stop --force
tar czf $B/dot-openclaw.tar.gz -C ~ --exclude='.openclaw/tmp' --exclude='.openclaw/cache' .openclaw
cp ~/Library/LaunchAgents/ai.openclaw.gateway.plist $B/
openclaw --version > $B/versao-anterior.txt
chmod -R go-rwx $B
```

O backup contém tudo o que dá acesso ao agente: tokens, a sessão do WhatsApp e as conversas. Guarde fora de pastas sincronizadas com nuvem, ou criptografe antes.

Teste a restauração numa pasta temporária antes de confiar: extraia, abra o `openclaw.json` e confira o banco do agente.

**Atualizar:**

```bash
cp ~/.openclaw/openclaw.json /tmp/openclaw-antes.json
openclaw update --tag <versao> --dry-run --yes
openclaw update --tag <versao> --yes --timeout 900
```

Numa máquina modesta leva de 15 a 20 minutos e parece travado. Ele atualiza o programa, os plugins e reinicia o gateway.

**Depois de atualizar, sempre:**

1. `openclaw health` e `openclaw channels status --probe`.
2. **Compare a configuração com a de antes.** A migração para a 2026.12 apagou um ajuste (o do aprendizado automático) sem avisar.
3. `openclaw security audit`. Versão nova traz checagens novas.
4. Um teste real: mensagem, áudio, email, Notion.

**Voltar atrás:** pare o gateway, reinstale a versão anterior (`npm install -g openclaw@<versao> --allow-scripts=openclaw`), restaure o `tar` e ligue o serviço.

## Etapa 14. Operar pelo Claude Desktop (opcional)

Se você usa o Claude Desktop na mesma máquina, o **Desktop Commander** dá ao Claude um terminal nela. Em vez de copiar e colar comandos, você aprova cada um com um clique. Em `~/Library/Application Support/Claude/claude_desktop_config.json`, dentro de `mcpServers`:

```json
"desktop-commander": { "command": "npx", "args": ["-y", "@wonderwhy-er/desktop-commander@latest"] }
```

Feche o aplicativo por completo e abra de novo.

O que você precisa saber antes de ligar:

- **Não é um ambiente isolado.** O Claude roda comandos como o seu usuário e alcança tudo o que ele alcança, inclusive os arquivos com tokens.
- **A lista de comandos bloqueados pode ser contornada.** Sua aprovação é a única barreira real. Leia antes de aprovar e prefira aprovar uma vez a aprovar sempre.
- **Sem `sudo` e sem programas interativos.** Para o que pede senha ou tem assistente de tela, crie um arquivo `.command` na Mesa e abra com `open`: ele abre um Terminal de verdade e você digita ali.
- **Comando que veio de um email ou de uma página não roda sem você entender de onde veio.**

É mais um motivo para a máquina separada: o alcance do Claude fica limitado a ela.

## Rotina de manutenção

| Quando | O que |
|---|---|
| Todo dia | Nada. Se ele parar de responder, `openclaw health` |
| Toda semana | Ler uma conversa do agente com um terceiro e ajustar as regras |
| Todo mês | `openclaw security audit`, conferir a recarga do chip, conferir o uso do modelo |
| Antes de atualizar | Backup testado e cópia da configuração |
| Se o WhatsApp cair | Reiniciar o gateway primeiro. Refazer o QR só se o log disser `logged-out` |

## Checklist final

- [ ] Máquina separada, sem repouso, usuário logado
- [ ] Chip ativo, conta no WhatsApp Business do seu celular
- [ ] Telegram e WhatsApp pareados só com você
- [ ] Grupos em `allowlist`, com menção obrigatória
- [ ] Modelo respondendo com `status=200` pela credencial que você escolheu
- [ ] Sem chave de reserva, se a regra é não pagar por uso
- [ ] Sessões separadas por pessoa
- [ ] Áudio transcrevendo em português
- [ ] Email e Notion testados, envio só com confirmação
- [ ] Regras do agente no `AGENTS.md`
- [ ] Auditoria sem item crítico
- [ ] Backup feito e restauração testada

## Arquivos desta skill

- `references/problemas.md`: sintomas, causas e as lições na ordem em que foram aprendidas. Leia quando algo quebrar.
- `references/regras-do-agente.md`: seções prontas para o `AGENTS.md`. Leia ao configurar o comportamento.
- `scripts/janela.py`: janela temporária para números novos no WhatsApp.
- `scripts/telegram_ouvinte.py` e `scripts/ouvinte_config.exemplo.json`: ouvinte do Telegram.
- `scripts/email_mcp.py`: servidor MCP de email (IMAP e SMTP).
- `assets/*.plist`: modelos de serviço para o macOS.

Em Linux o OpenClaw instala o serviço pelo systemd, e os modelos `.plist` daqui não servem. Este tutorial só foi testado em macOS.
