import re
import os
import json
from openai import OpenAI

# ================= EXTRAÇÃO WHATSAPP =================

def extrair_conversa_whatsapp(texto, nome_vendedor):

    linhas = texto.split("\n")

    conversa_formatada = []
    vendedor_msgs = []
    cliente_msgs = []

    padrao = r"^\[?(\d{1,2}/\d{1,2}/\d{2,4}),?\s?(\d{1,2}:\d{2}(?::\d{2})?)\]?\s?-?\s?(.*?):\s(.*)"

    for linha in linhas:
        match = re.match(padrao, linha)

        if match:
            nome = match.group(3).strip()
            mensagem = match.group(4).strip()

            conversa_formatada.append(f"{nome}: {mensagem}")

            if nome.lower() == nome_vendedor.lower():
                vendedor_msgs.append(mensagem)
            else:
                cliente_msgs.append(mensagem)

    conversa_texto = "\n".join(conversa_formatada)

    return conversa_texto, vendedor_msgs, cliente_msgs


# ================= ANÁLISE PREMIUM OPENAI =================

def analisar_conversa_ia(conversa_texto):

    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    prompt = f"""
Você é um especialista em vendas de motocicletas Yamaha no Brasil.

Analise profundamente a conversa abaixo entre vendedor e cliente.

Gere a resposta OBRIGATORIAMENTE em JSON no seguinte formato:

{{
    "controle_conversa": 0-100,
    "investigacao_necessidades": 0-100,
    "exploracao_dor": 0-100,
    "autoridade_vendedor": 0-100,
    "argumentacao_valor": 0-100,
    "tecnicas_fechamento": 0-100,
    "conexao_emocional": 0-100,
    "clareza_objetividade": 0-100,
    "nota_final": 0-100,
    "pontos_fortes": "texto detalhado",
    "pontos_fracos": "texto detalhado",
    "melhorias_praticas": "texto detalhado com exemplos reais",
    "frase_ideal_sugerida": "exemplo de frase ideal que poderia ter sido usada"
}}

Conversa:
{conversa_texto}
"""

    try:

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": "Você é um especialista em vendas consultivas de alta performance."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.7
        )

        conteudo = response.choices[0].message.content

        # tenta converter em JSON
        try:
            return json.loads(conteudo)
        except:
            # se a IA retornar texto fora do JSON, retorna texto bruto
            return {"erro": "Resposta não estruturada", "texto": conteudo}

    except Exception as e:
        return {"erro": str(e)}