import numpy as np
MODELO_EMBEDDINGS = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
STOPWORDS = 'a o as os um uma de da do das dos e em no na nos nas para por com que se ao aos\nou mais como mas seu sua seus suas ele ela isso esse essa este esta qual quais quando onde\nquem foi ser sao estao ter tem ha'.split()
_modelo = None

def embeddings(textos: list[str]) -> np.ndarray:
    global _modelo
    if _modelo is None:
        from fastembed import TextEmbedding
        _modelo = TextEmbedding(MODELO_EMBEDDINGS)
    return np.array(list(_modelo.embed(textos)))

def tfidf(textos: list[str], pergunta: str) -> tuple[np.ndarray, np.ndarray]:
    from sklearn.feature_extraction.text import TfidfVectorizer
    vetorizador = TfidfVectorizer(strip_accents='unicode', lowercase=True, stop_words=STOPWORDS)
    matriz = vetorizador.fit_transform(textos).toarray()
    return (matriz, vetorizador.transform([pergunta]).toarray()[0])

def similaridade_cosseno(vetor: np.ndarray, matriz: np.ndarray) -> np.ndarray:
    normas = np.linalg.norm(matriz, axis=1) * np.linalg.norm(vetor)
    return matriz @ vetor / np.where(normas == 0, 1, normas)
