from langchain_core.tools import tool
from app.rag.busca import buscar

@tool(description='Busca trechos nos documentos educativos do FinBot sobre renda fixa, CDI, Selic,\nTesouro Direto, fundos imobiliários (FIIs), ações, B3 e impostos.\nconsulta: palavras-chave em português, ex.: "tabela regressiva imposto renda CDB".\nRetorna até 3 trechos com o nome do arquivo de origem no campo "fonte".')
def buscar_documentos(consulta: str) -> list[dict]:
    resultados = buscar(consulta, k=3)
    return resultados or [{'aviso': 'nenhum trecho encontrado'}]
