import json_repair


def ler_json(texto: str) -> dict:
    resultado = json_repair.loads(texto or "")
    return resultado if isinstance(resultado, dict) else {}
