from flask import Flask, request, jsonify
import hmac
import hashlib
import os
import threading
import sys
from github import Github, Auth
from google import genai
from dotenv import load_dotenv

# Carrega variáveis de ambiente do arquivo .env
load_dotenv()

app = Flask(__name__)

# Configurações
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Valida variáveis de ambiente obrigatórias
def validate_environment():
    missing = []
    if not WEBHOOK_SECRET:
        missing.append("WEBHOOK_SECRET")
    if not GITHUB_TOKEN:
        missing.append("GITHUB_TOKEN")
    if not GEMINI_API_KEY:
        missing.append("GEMINI_API_KEY")
    
    if missing:
        print(f"❌ ERRO: Variáveis de ambiente faltando: {', '.join(missing)}")
        print("Configure essas variáveis no arquivo .env")
        sys.exit(1)
    
    print("✅ Todas as variáveis de ambiente estão configuradas")

validate_environment()

# Configura cliente Gemini
gemini_client = genai.Client(api_key=GEMINI_API_KEY)

def verify_signature(req):
    # Segurança: Valida se o request veio mesmo do GitHub
    signature = req.headers.get('X-Hub-Signature-256')
    if not signature: return False
    
    sha_name, signature = signature.split('=')
    mac = hmac.new(WEBHOOK_SECRET.encode(), req.data, hashlib.sha256)
    return hmac.compare_digest(mac.hexdigest(), signature)

@app.route('/webhook', methods=['POST'])
def handle_webhook():
    if not verify_signature(request):
        return jsonify({"msg": "Assinatura inválida"}), 403

    event = request.headers.get('X-GitHub-Event')
    payload = request.json

    # Só nos interessa quando PR é aberta ou sincronizada (commit novo)
    if event == 'pull_request' and payload['action'] in ['opened', 'synchronize']:
        pr_number = payload['number']
        repo_name = payload['repository']['full_name']
        
        # Inicia o processamento em background (para não travar o webhook)
        thread = threading.Thread(target=process_pr, args=(repo_name, pr_number))
        thread.daemon = True
        thread.start()
        
        print(f"🚀 Iniciado processamento da PR #{pr_number} em background")
        
    return jsonify({"msg": "Recebido"}), 200

def process_pr(repo_name, pr_number):
    try:
        # 1. Conecta no GitHub
        auth = Auth.Token(GITHUB_TOKEN)
        g = Github(auth=auth)
        repo = g.get_repo(repo_name)
        pr = repo.get_pull(pr_number)
        
        # 2. Pega os arquivos modificados e o diff
        files = pr.get_files()
        diff_content = ""
        
        for file in files:
            diff_content += f"\n\n=== Arquivo: {file.filename} ===\n"
            diff_content += f"Status: {file.status}\n"
            diff_content += f"Adições: +{file.additions} | Remoções: -{file.deletions}\n"
            if file.patch:
                diff_content += f"\nDiff:\n{file.patch}\n"
        
        # 3. Chama Gemini para analisar
        prompt = f"""
Você é um revisor de código experiente. Analise o seguinte Pull Request e tome uma decisão: APROVAR ou RECUSAR.

**Título do PR:** {pr.title}
**Descrição:** {pr.body or "Sem descrição"}

**Mudanças:**
{diff_content}

Critérios para APROVAR:
- Código está funcional e sem bugs evidentes
- Segue boas práticas
- Não introduz vulnerabilidades de segurança
- Mudanças fazem sentido

Critérios para RECUSAR:
- Bugs críticos ou erros de lógica
- Vulnerabilidades de segurança
- Código de má qualidade
- Falta de tratamento de erros em pontos críticos

IMPORTANTE: Você DEVE decidir entre APROVAR ou RECUSAR. Não deixe pendente.

Formato da resposta (OBRIGATÓRIO):
DECISÃO: [APROVAR ou RECUSAR]
COMENTÁRIO: [seu comentário detalhado com pontos positivos e/ou problemas encontrados]
"""
        
        response = gemini_client.models.generate_content(
            model='gemini-3-flash-preview',
            contents=prompt
        )
        ai_review = response.text
        
        # 4. Processa a resposta do Gemini
        if "DECISÃO: APROVAR" in ai_review or "DECISAO: APROVAR" in ai_review:
            decision = "APPROVE"
        elif "DECISÃO: RECUSAR" in ai_review or "DECISAO: RECUSAR" in ai_review:
            decision = "REQUEST_CHANGES"
        else:
            # Se não encontrar decisão clara, recusa por segurança
            decision = "REQUEST_CHANGES"
            ai_review = "⚠️ Não foi possível determinar uma decisão clara. Por favor, revise manualmente.\n\n" + ai_review
        
        # Extrai apenas o comentário (remove a linha de decisão)
        if "COMENTÁRIO:" in ai_review:
            comment = ai_review.split("COMENTÁRIO:", 1)[-1].strip()
        else:
            comment = ai_review

        # PEQUENA GAMBIARRA PARA TESTE LOCAL:
        # Se você estiver testando sozinho (Autoreview), mude a linha abaixo para "COMMENT"
        decision = "COMMENT"
    
        # 5. Posta o Review no GitHub, não pode ser a mesma conta que criou o PR
        pr.create_review(
            body=comment,
            event=decision
        )
        
        print(f"✅ Processado PR #{pr_number} - Decisão: {decision}")
        
    except Exception as e:
        print(f"❌ Erro ao processar PR #{pr_number}: {str(e)}")
        # Tenta postar um comentário sobre o erro
        try:
            pr.create_issue_comment(f"⚠️ Erro ao revisar automaticamente: {str(e)}")
        except:
            pass

if __name__ == '__main__':
    app.run(port=3000)