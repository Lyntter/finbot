import numpy as np
from app.config.settings import settings
from app.rag import vetores
from app.rag.indexador import colecao

def buscar(consulta: str, k: int=3) -> list[dict]:
    chunks = list(colecao().find({}, {'_id': 0}))
    if not chunks:
        return []
    if settings.rag_modo == 'embeddings':
        matriz = np.array([c['vetor'] for c in chunks])
        vetor = vetores.embeddings([consulta])[0]
    else:
        matriz, vetor = vetores.tfidf([c['texto'] for c in chunks], consulta)
    notas = vetores.similaridade_cosseno(vetor, matriz)
    melhores = np.argsort(notas)[::-1][:k]
    return [{'fonte': chunks[i]['fonte'], 'trecho': chunks[i]['texto'], 'nota': round(float(notas[i]), 3)} for i in melhores if notas[i] > 0]
