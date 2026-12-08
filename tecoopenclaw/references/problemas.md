# Problemas conhecidos e como resolver

Tudo aqui aconteceu numa instalação real, entre outubro e dezembro de 2026. Leia a tabela do sintoma para a causa. Mais abaixo estão as lições, na ordem em que foram aprendidas.

## Por sintoma

### Instalação

| Sintoma | Causa | O que fazer |
|---|---|---|
| O instalador para em "Installing Homebrew" | Mac com processador Intel. O Homebrew só instala em Apple Silicon | Instalar o Node pelo pacote `.pkg` de nodejs.org e o OpenClaw por `npm install -g` (Etapa 1 e 2) |
| O assistente de configuração fecha antes de pedir os canais | Comportamento observado na versão de outubro | Seguir por comando: `channels add`, `gateway install` |
| `osascript` falha com "tempo limite do AppleEvent (-1712)" | Falta permissão de Automação para controlar o Terminal | Criar um arquivo `.command` e abrir com `open` |
| Logo após instalar: `Gateway unreachable ECONNREFUSED` | O gateway leva uns 25 segundos para subir | Esperar e rodar `openclaw health` |

### WhatsApp

| Sintoma | Causa | O que fazer |
|---|---|---|
| O QR não aparece | `channels add` só registra a conta | O QR vem de `openclaw channels login --channel whatsapp`, num Terminal de verdade |
| `logged-out` ou erro 401 | O celular da conta foi trocado, o aparelho conectado foi removido, ou o WhatsApp derrubou a sessão | Refazer o QR e reiniciar o gateway |
| `conflict (status=440)` depois de escanear | A janela do `channels login` continua aberta, disputando a sessão | Fechar a janela (`pkill -f "channels login"`) e reiniciar o gateway |
| Erro 503 seguido de 405 em todas as tentativas, conta continua "linked" | O WhatsApp passou a recusar a versão que o programa anuncia. Aconteceu duas vezes em uma semana | Reiniciar o gateway. **Não refazer o QR.** O OpenClaw 2026.12.4 passou a buscar essa versão ao vivo, o que ataca a causa. Não houve tempo de observar se resolve de vez |
| Depois de 12 tentativas o canal fica parado para sempre | O OpenClaw trata como desconexão terminal e não tenta de novo | Reiniciar o gateway. Dá para automatizar com um serviço que rode `openclaw health` de tempos em tempos e reinicie se o canal estiver parado (não incluído nesta skill) |
| Pessoa nova escreve e não recebe resposta | Política de pareamento: ela recebeu um código | `openclaw pairing approve whatsapp <codigo>` |
| O lugar que o agente contatou respondeu e o agente não viu | O número não estava liberado | `janela.py add +55...` antes da primeira mensagem (Etapa 10) |
| O agente responde tudo num grupo | Falta exigir menção | `channels.whatsapp.groups["*"].requireMention: true` |
| A sessão cai a cada duas semanas | O celular da conta ficou mais de 14 dias sem internet | Manter a conta num celular que você usa todo dia (Etapa 0) |

### Modelo e cobrança

| Sintoma | Causa | O que fazer |
|---|---|---|
| "Couldn't sign in to the AI service" | Token da assinatura inválido ou vencido | Gerar outro com `claude setup-token` e salvar de novo (Etapa 5) |
| Cobrança inesperada na chave de API | Existe um perfil de chave como reserva, e o da assinatura falhou | Remover os perfis de chave e deixar só o da assinatura, se a ideia é não pagar por uso |
| O agente responde com um modelo menor que o configurado | A sessão ficou presa no modelo de reserva depois de uma falha | O dono manda `/model sonnet` (ou o nome do modelo) no chat |
| `models auth list` e `mcp probe` respondem "requires exclusive offline state ownership" | Na 2026.12 esses comandos não rodam com o gateway ligado | Testar pelo próprio agente, ou parar o gateway antes |

### Comportamento do agente

| Sintoma | Causa | O que fazer |
|---|---|---|
| Aparece "💾 Learned: created ..." no meio da conversa | O aprendizado automático de skills está ligado | `openclaw config set plugins.entries.skill-workshop.config.autonomous.mode off`. **Conferir depois de cada atualização**: a migração para a 2026.12 apagou essa configuração |
| O agente agradece três vezes a mesma pessoa | Ele queria ficar em silêncio e o sistema insistiu por uma resposta | Regra de silêncio no `AGENTS.md`. Melhorou nas versões novas |
| O agente não sabe quem é a pessoa que respondeu | Sessões separadas por pessoa, sem caderno de recados | Registrar o recado em `errands.md` antes de contatar |
| Mensagens longas e formais com terceiros | Estilo padrão do modelo | Seção de estilo no `AGENTS.md`, com exemplos reais |
| Áudio chega e o agente não entende | Nenhuma transcrição configurada. O modelo de texto não ouve | Etapa 8 |

### Telegram e monitoramento

| Sintoma | Causa | O que fazer |
|---|---|---|
| `getMe returned 404` | Token do bot errado ou colado pela metade | Registrar o canal de novo, conferindo o tamanho do token (uns 46 caracteres) |
| Alertas de outro bot não chegam ao agente | Bot do Telegram não enxerga mensagem de outro bot. É regra do Telegram | Ouvinte com conta de pessoa (Etapa 11) |
| O ouvinte ficou mudo | Sem regras (normal), ou o bot de origem parou de mandar, ou o serviço caiu | Ver `ouvinte.log`, rodar `--historico`, conferir o serviço |
| `openclaw message send` reclama de `--target` | A opção é `--target`, não `--to` | Corrigir o comando |

### Atualização e segurança

| Sintoma | Causa | O que fazer |
|---|---|---|
| `openclaw gateway stop` se recusa a parar | A versão nova pede confirmação | `openclaw gateway stop --force` |
| A atualização parece travada | Em máquina modesta ela leva de 15 a 20 minutos | Esperar. Acompanhar pelos relatórios em `~/.openclaw/update-reports/` |
| A auditoria passa a acusar pontos críticos depois de atualizar | A auditoria ficou mais rigorosa. Grupo aberto com agente que tem terminal é o caso típico | Etapa 12 |
| Auditoria acusa skills com comando de instalação por `curl` encadeado em `bash`, ou segredo no texto | Skills importadas de outro agente ou de terceiros | Tirar da pasta de skills e manter só o que você leu |

## Lições, na ordem em que foram aprendidas

1. **Processador Intel muda a instalação.** Sem Homebrew, o caminho é o pacote oficial do Node e o npm. Também não cabe modelo de IA local em 8 GB.
2. **Segredo não passa pelo chat.** Um token apareceu num print colado na conversa. Desde então, senhas e tokens são digitados numa janela do Terminal aberta por um arquivo `.command`.
3. **Token velho pode ser aceito e não funcionar.** Um token de assinatura antigo foi salvo sem erro, mas o provedor recusava cada chamada. Como havia uma chave de API de reserva, o agente rodou dias cobrando por uso sem ninguém perceber. Conferir no log qual credencial respondeu (`status=200`) depois de configurar.
4. **Reserva paga é cobrança silenciosa.** Se a regra é não pagar por uso, não pode existir chave de reserva. O preço é o agente ficar mudo quando a assinatura falha, e isso é melhor do que a surpresa na fatura.
5. **Uma sessão para todo mundo vaza contexto.** No padrão, todas as conversas diretas caem na mesma sessão. O que o dono disse fica ao alcance da conversa com um terceiro. Sessões separadas por pessoa resolvem, e o caderno de recados liga as pontas.
6. **Quem o agente chama não consegue responder.** O pareamento barra desconhecidos, inclusive os que o próprio agente contatou. A janela temporária libera só aquele número, por 72 horas.
7. **Bot não fala com bot.** Para vigiar um bot de alertas, é preciso uma conta de pessoa. Um script simples faz isso sem gastar nada de IA.
8. **Serviço de alerta manda o país inteiro.** O filtro tem que ser por nome exato, com teste contra nomes parecidos. Palavra genérica dispara à toa.
9. **A conexão do WhatsApp é não oficial e quebra.** Depende de o WhatsApp não mudar nada. Serve para assistente pessoal. Não serve como canal de atendimento de uma empresa.
10. **Atualização apaga configuração.** A migração para a 2026.12 removeu um ajuste sem avisar. Guardar a config antiga e comparar chave por chave depois de atualizar.
11. **Backup com o serviço ligado não é backup.** Os bancos precisam estar parados para a cópia sair inteira. E backup só conta depois de testar a restauração.
