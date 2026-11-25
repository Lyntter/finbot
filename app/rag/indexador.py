from pathlib import Path
from app.config.settings import settings
from app.rag import vetores
from app.repository import mongo
PASTA = Path(__file__).resolve().parents[2] / 'documentos'

def colecao():
    return mongo.banco()['chunks']

def ler_documentos(pasta: Path=PASTA) -> list[dict]:
    documentos = []
    for arquivo in sorted(pasta.glob('*')):
        if arquivo.suffix in ('.md', '.txt'):
            texto = arquivo.read_text(encoding='utf-8')
        elif arquivo.suffix == '.pdf':
            from pypdf import PdfReader
            paginas = [' '.join((pagina.extract_text() or '').split()) for pagina in PdfReader(arquivo).pages]
            texto = '\n\n'.join((p for p in paginas if p))
        else:
            continue
        documentos.append({'fonte': arquivo.name, 'texto': texto})
    return documentos

def dividir_paragrafo(paragrafo: str, tamanho: int) -> list[str]:
    if len(paragrafo) <= tamanho:
        return [paragrafo]
    partes, atual = ([], '')
    for palavra in paragrafo.split():
        if atual and len(atual) + 1 + len(palavra) > tamanho:
            partes.append(atual)
            atual = palavra
        else:
            atual = f'{atual} {palavra}'.strip()
    if atual:
        partes.append(atual)
    return partes

def quebrar_em_chunks(texto: str, tamanho: int=700, sobreposicao: int=1) -> list[str]:
    paragrafos = [parte for p in texto.split('\n\n') if p.strip() for parte in dividir_paragrafo(p.strip(), tamanho)]
    chunks, atual = ([], [])
    for paragrafo in paragrafos:
        if atual and len('\n\n'.join(atual + [paragrafo])) > tamanho:
            chunks.append('\n\n'.join(atual))
            atual = atual[-sobreposicao:] if sobreposicao else []
        atual.append(paragrafo)
    if atual:
        chunks.append('\n\n'.join(atual))
    return chunks

def indexar(pasta: Path=PASTA) -> int:
    registros = [{'fonte': doc['fonte'], 'ordem': i, 'texto': chunk} for doc in ler_documentos(pasta) for i, chunk in enumerate(quebrar_em_chunks(doc['texto']))]
    if settings.rag_modo == 'embeddings':
        for registro, vetor in zip(registros, vetores.embeddings([r['texto'] for r in registros])):
            registro['vetor'] = vetor.tolist()
    colecao().delete_many({})
    if registros:
        colecao().insert_many(registros)
    return len(registros)
