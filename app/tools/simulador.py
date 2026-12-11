from langchain_core.tools import tool

from app.tools.mercado import buscar_taxas


def aliquota_ir(dias: int) -> float:
    if dias <= 180:
        return 0.225
    if dias <= 360:
        return 0.20
    if dias <= 720:
        return 0.175
    return 0.15


def _resultado(valor: float, bruto: float, aliquota: float) -> dict:
    imposto = (bruto - valor) * aliquota
    return {"valor_bruto": round(bruto, 2), "imposto_renda": round(imposto, 2),
            "valor_liquido": round(bruto - imposto, 2)}


def simular(valor: float, meses: int, percentual_cdi: float, cdi_aa: float, selic_aa: float) -> dict:
    anos = meses / 12
    dias = round(meses * 365 / 12)
    aliquota = aliquota_ir(dias)
    taxa_cdb = (cdi_aa / 100) * (percentual_cdi / 100)
    taxa_poupanca_mes = 0.005 if selic_aa > 8.5 else (1 + 0.7 * selic_aa / 100) ** (1 / 12) - 1
    return {
        "parametros": {"valor": valor, "meses": meses, "percentual_cdi": percentual_cdi,
                       "cdi_aa": cdi_aa, "selic_aa": selic_aa, "aliquota_ir": f"{aliquota * 100:.1f}%"},
        f"CDB {percentual_cdi:g}% do CDI": _resultado(valor, valor * (1 + taxa_cdb) ** anos, aliquota),
        "Tesouro Selic": _resultado(valor, valor * (1 + selic_aa / 100) ** anos, aliquota),
        "Poupança (isenta)": _resultado(valor, valor * (1 + taxa_poupanca_mes) ** meses, 0.0),
        "observacao": "Simplificado: sem TR, sem taxa de custódia, sem IOF.",
    }


@tool(description="Simula quanto um valor rende em CDB (% do CDI), Tesouro Selic e poupança, já descontando\no imposto de renda, usando as taxas ATUAIS do Banco Central.\nvalor: quantia em reais (ex.: 1000). meses: prazo em meses (1 ano = 12).\npercentual_cdi: quanto o CDB paga do CDI (ex.: 110 para 110% do CDI).")
def simular_investimento(valor: float = 1000.0, meses: int = 12, percentual_cdi: float = 100.0) -> dict:
    try:
        taxas = buscar_taxas()
    except Exception as erro:
        return {"erro": f"não consegui buscar as taxas agora ({erro})"}
    resultado = simular(valor, meses, percentual_cdi, taxas["cdi_aa"]["valor"], taxas["selic_meta_aa"]["valor"])
    resultado["fonte"] = "Banco Central do Brasil (SGS) + cálculo do simulador"
    return resultado
