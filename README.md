# 🤖 GitHub PR Review Bot - Powered by Gemini AI

Bot automatizado que revisa Pull Requests do GitHub usando inteligência artificial do Google Gemini.

## 📋 Descrição

Este projeto implementa um webhook que recebe notificações de Pull Requests do GitHub e automaticamente:
- Analisa o código modificado
- Identifica bugs, vulnerabilidades e más práticas
- Aprova ou solicita mudanças baseado em critérios de qualidade
- Posta comentários detalhados com a análise

## ✨ Funcionalidades

- ✅ **Revisão Automática**: Análise inteligente de código usando Gemini 1.5 Flash
- ✅ **Decisões Binárias**: Aprova ou recusa PRs automaticamente
- ✅ **Processamento Assíncrono**: Usa threading para não bloquear webhooks
- ✅ **Segurança**: Validação de assinatura HMAC dos webhooks do GitHub
- ✅ **Análise Detalhada**: Avalia bugs, segurança, boas práticas e qualidade do código

## 🛠️ Tecnologias

- **Python 3.13+**
- **Flask** - Framework web para receber webhooks
- **PyGithub** - Integração com API do GitHub
- **Google Generative AI** - IA para análise de código
- **python-dotenv** - Gerenciamento de variáveis de ambiente

## 📦 Instalação

1. Clone o repositório:
```bash
git clone <seu-repositorio>
cd poc-github-review-gemini
```

2. Crie e ative um ambiente virtual:
```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows
```

3. Instale as dependências:
```bash
pip install -r requirements.txt
```

## ⚙️ Configuração

### 1. Variáveis de Ambiente

Crie um arquivo `.env` na raiz do projeto com:

```env
WEBHOOK_SECRET=seu_secret_aqui
GITHUB_TOKEN=ghp_seu_token_aqui
GEMINI_API_KEY=sua_chave_gemini_aqui
```

#### Como obter as credenciais:

**WEBHOOK_SECRET:**
- Gere uma string aleatória segura
- Exemplo: `openssl rand -hex 32`

**GITHUB_TOKEN:**
- Acesse GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
- Gere um token com permissão `repo` completa
- ⚠️ **IMPORTANTE**: Use um token de uma conta diferente do autor da PR (o GitHub não permite self-review)

**GEMINI_API_KEY:**
- Acesse [Google AI Studio](https://aistudio.google.com/app/apikey)
- Crie uma API Key

### 2. Configurar Webhook no GitHub

1. Vá no seu repositório → Settings → Webhooks → Add webhook
2. **Payload URL**: `http://seu-servidor:3000/webhook` (use ngrok para testes locais)
3. **Content type**: `application/json`
4. **Secret**: O mesmo valor de `WEBHOOK_SECRET`
5. **Events**: Selecione "Let me select individual events" → Marque apenas "Pull requests"
6. Salve o webhook

### 3. Expor servidor localmente (para testes)

Use ngrok para expor seu servidor local:
```bash
ngrok http 3000
```

Copie a URL gerada (ex: `https://abc123.ngrok.io`) e use como Payload URL no webhook.

## 🚀 Uso

### Iniciar o servidor:

```bash
python3 server.py
```

Você verá:
```
✅ Todas as variáveis de ambiente estão configuradas
 * Running on http://127.0.0.1:3000
```

### Fluxo de funcionamento:

1. Desenvolvedor abre/atualiza uma Pull Request
2. GitHub envia webhook para seu servidor
3. Bot valida a assinatura HMAC
4. Processa a PR em background (threading)
5. Coleta diff de todos os arquivos modificados
6. Envia para Gemini AI analisar
7. Posta review no GitHub com decisão (APPROVE ou REQUEST_CHANGES)

## 📁 Estrutura do Projeto

```
poc-github-review-gemini/
├── server.py           # Servidor Flask principal
├── .env                # Credenciais (não commitado)
├── .env.example        # Template de variáveis
├── .gitignore          # Arquivos ignorados
├── requirements.txt    # Dependências Python
└── README.md          # Este arquivo
```

## 🔒 Segurança

- ✅ Validação HMAC SHA-256 de todos os webhooks
- ✅ Variáveis sensíveis em `.env` (não versionado)
- ✅ Validação de configuração ao iniciar
- ⚠️ **IMPORTANTE**: Use HTTPS em produção (ngrok fornece automaticamente)

## ⚠️ Limitações Conhecidas

- O GitHub não permite que uma conta aprove sua própria PR (use conta bot separada)
- Diffs muito grandes podem exceder limites da API do Gemini
- Servidor Flask de desenvolvimento (use Gunicorn/uWSGI em produção)

## 🔄 Próximas Melhorias

- [ ] Implementar limite de tamanho de diff
- [ ] Usar modelo Gemini mais estável (gemini-1.5-flash)
- [ ] Adicionar rate limiting
- [ ] Melhorar logging estruturado
- [ ] Adicionar suporte a comentários em linhas específicas

## 📝 Licença

Este projeto é uma POC (Proof of Concept) para demonstração.

## 👤 Autor

Ronaldo

---

**Nota**: Este é um servidor de desenvolvimento. Para produção, configure um servidor WSGI apropriado (Gunicorn, uWSGI) e use HTTPS.
