# Agente para Empreendedores

**by [@horabruno](https://www.instagram.com/horabruno)**

Um passo a passo para você montar o seu próprio assistente de IA: ele atende no WhatsApp e no Telegram, ouve áudio, lê e escreve email, consulta o Notion e resolve recados com outras pessoas, como marcar um técnico ou reservar um restaurante. Roda numa máquina sua, ligado o dia inteiro. O meu se chama Leo.

Não sou programador. Montei o Leo conversando com o Claude, errando e consertando, entre outubro e dezembro de 2026. Este repositório é o que sobrou de útil desse caminho: o tutorial em 15 etapas, os scripts que uso e a lista dos problemas que apareceram, com a causa e o conserto de cada um.

O agente roda no [OpenClaw](https://openclaw.ai), um programa de código aberto. O tutorial está empacotado como uma *skill* do Claude: você instala e o Claude te guia etapa por etapa, no seu ritmo.

## Antes de começar, três avisos

**A conexão do WhatsApp é não oficial.** O OpenClaw se liga como um "aparelho conectado" do WhatsApp Web. Isso contraria os termos do WhatsApp, pode cair sem aviso e o número pode ser bloqueado. Serve para um assistente pessoal. Não use como canal de atendimento da sua empresa.

**O agente tem acesso à máquina onde mora.** Ele roda comandos e lê arquivos. Por isso o tutorial começa pedindo um ambiente separado, e isso não é capricho.

**Foi testado numa instalação só.** Um Mac Intel com 8 GB, macOS 15, OpenClaw 2026.12.4. Em Linux ou Windows, e em versões mais novas do OpenClaw, espere diferenças.

## O que você precisa

- **Uma máquina só para o agente.** Um laptop velho ou mini PC é o ideal. Uma máquina virtual serve. No seu computador do dia a dia, não.
- **Um chip só para o agente.** Um pré-pago resolve.
- **O seu celular com dois WhatsApps.** O normal continua no seu número pessoal. O WhatsApp Business fica com o número do agente. Assim você acompanha tudo o que ele conversa e assume quando quiser.
- **Um modelo de IA.** Assinatura do Claude ou chave de API. O tutorial explica a diferença e como não ser cobrado sem perceber.
- **Opcional:** conta na Groq para o agente entender áudio, um email só dele e o Notion.

## Como usar

### Caminho 1: o Claude te guia (recomendado)

1. Baixe o arquivo [`tecoopenclaw.zip`](tecoopenclaw.zip) (abra o link e clique em **Download**).
2. No Claude, vá em **Customize > Skills**, clique em **+**, depois em **Create skill** e **Upload a skill**. Envie o zip sem descompactar.
3. Abra uma conversa nova e escreva:

   > Quero montar meu agente com OpenClaw. Começa pela Etapa 0.

Se a área de Skills não aparecer, ative a criação de arquivos em **Settings > Capabilities**. Os nomes dos menus mudam de vez em quando; o caminho oficial está na [central de ajuda do Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

O Claude no navegador explica e confere, mas quem digita os comandos na máquina do agente é você. Para ele mesmo executar, veja a Etapa 14 do tutorial, que fala do Claude Desktop e dos riscos disso.

### Caminho 2: Claude Code

```bash
git clone https://github.com/horabruno/agente-para-empreendedores.git
mkdir -p ~/.claude/skills
cp -R agente-para-empreendedores/tecoopenclaw ~/.claude/skills/
```

### Caminho 3: só ler

O tutorial inteiro está em [`tecoopenclaw/SKILL.md`](tecoopenclaw/SKILL.md) e dá para seguir sem IA nenhuma.

## O que tem aqui

| Arquivo | O que é |
|---|---|
| [`tecoopenclaw/SKILL.md`](tecoopenclaw/SKILL.md) | O tutorial, da Etapa 0 (decisões) à 14 (Claude Desktop), com rotina de manutenção e checklist |
| [`tecoopenclaw/references/problemas.md`](tecoopenclaw/references/problemas.md) | Problemas por sintoma, com causa e conserto, e as lições na ordem em que foram aprendidas |
| [`tecoopenclaw/references/regras-do-agente.md`](tecoopenclaw/references/regras-do-agente.md) | Regras de comportamento prontas para colar no agente: como falar com terceiros, quando ficar quieto, como tratar email |
| [`tecoopenclaw/scripts/janela.py`](tecoopenclaw/scripts/janela.py) | Libera por 72 horas o número de quem o agente procurou, para a pessoa conseguir responder |
| [`tecoopenclaw/scripts/telegram_ouvinte.py`](tecoopenclaw/scripts/telegram_ouvinte.py) | Vigia bots e canais do Telegram e avisa quando uma mensagem bate numa regra sua |
| [`tecoopenclaw/scripts/email_mcp.py`](tecoopenclaw/scripts/email_mcp.py) | Dá ao agente as ferramentas de ler e enviar email |
| [`tecoopenclaw/assets/`](tecoopenclaw/assets) | Modelos de serviço do macOS para os scripts rodarem sozinhos |
| [`tecoopenclaw.zip`](tecoopenclaw.zip) | A mesma pasta `tecoopenclaw`, pronta para enviar ao Claude |

## Outra skill: recenturion

Além do tutorial do agente, este repositório guarda a skill `recenturion`. Ela é um resumo, com as minhas palavras, do método de arquitetura de receita que aprendi numa palestra de Renata Centurion, da Winning by Design: os seis modelos, a ampulheta, as três métricas por fase, as escolhas de ida ao mercado e o roteiro SPICED. Serve para o Claude te ajudar a diagnosticar vendas, marketing e atendimento de uma empresa.

A metodologia é da Winning by Design. O resumo é independente, não é material oficial e não traz casos, números nem frases da palestra. Para o método completo, procure os materiais e os cursos deles.

| Arquivo | O que é |
|---|---|
| [`recenturion/SKILL.md`](recenturion/SKILL.md) | A skill, que também dá para ler sem IA nenhuma |
| [`recenturion.zip`](recenturion.zip) | A mesma pasta `recenturion`, pronta para enviar ao Claude |

Para instalar, siga os mesmos caminhos de cima, trocando `tecoopenclaw` por `recenturion`.

## Cuidado com os seus dados

Nada aqui contém número, email, senha ou token de ninguém. Mantenha assim se for copiar ou adaptar: o `.gitignore` já barra os arquivos que guardam segredos (`ouvinte_config.json`, `*.session`, `openclaw.json`, `.env`), mas confira antes de publicar qualquer coisa sua. Senha e token você digita no Terminal da máquina do agente, nunca cola numa conversa com IA.

## Licença e responsabilidade

Licença [MIT](LICENSE): use, copie e adapte à vontade. Tudo é fornecido como está, sem garantia. Este projeto não tem vínculo com OpenClaw, Anthropic, WhatsApp, Meta, Telegram, Groq, Notion ou Winning by Design, e as regras de cada um desses serviços valem para você. Leia os termos antes de ligar o seu.

Achou um erro ou tem uma melhoria? Abra uma *issue* aqui no repositório.
