import json

def carregar_config():
    with open("config.json", "r", encoding="utf-8") as f:
        return json.load(f)

def calcular_metricas(vendedor_msgs, cliente_msgs):

    config = carregar_config()

    vendedor_texto = " ".join(vendedor_msgs)
    cliente_texto = " ".join(cliente_msgs)

    vendedor_palavras = len(vendedor_texto.split())
    cliente_palavras = len(cliente_texto.split())
    total_palavras = vendedor_palavras + cliente_palavras

    if total_palavras == 0:
        return None

    percentual_cliente = (cliente_palavras / total_palavras) * 100

    perguntas = vendedor_texto.count("?")

    score_dor = sum([1 for palavra in config["palavras_dor"]
                     if palavra in vendedor_texto.lower()])

    score_fechamento = sum([1 for palavra in config["palavras_fechamento"]
                            if palavra in vendedor_texto.lower()])

    equilibrio = 100 - abs(70 - percentual_cliente)

    pesos = config["pesos"]

    nota_final = (
        percentual_cliente * (pesos["participacao"] / 100) +
        min(perguntas * 10, 100) * (pesos["perguntas"] / 100) +
        min(score_dor * 20, 100) * (pesos["dor"] / 100) +
        min(score_fechamento * 25, 100) * (pesos["fechamento"] / 100) +
        equilibrio * (pesos["equilibrio"] / 100)
    )

    return {
        "percentual_cliente": percentual_cliente,
        "perguntas": perguntas,
        "dor": score_dor,
        "fechamento": score_fechamento,
        "equilibrio": equilibrio,
        "nota_final": min(nota_final, 100)
    }