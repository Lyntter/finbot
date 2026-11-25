from app.config.settings import settings
from app.rag.busca import buscar
from app.rag.indexador import indexar
print(f'Modo: {settings.rag_modo} | pedaços indexados: {indexar()}')
for r in buscar('Quanto de imposto pago no CDB depois de 2 anos?'):
    print(f"\n[{r['fonte']}] nota={r['nota']}\n{r['trecho'][:200]}...")
