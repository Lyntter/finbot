import json
import time
import uuid
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents import grafo
from app.config.settings import settings
from app.llm import fabrica
from app.prompts import catalogo
from app.utils.json_seguro import ler_json

CASOS = json.loads((Path(__file__).parent / "casos_avaliacao.json").read_text(encoding="utf-8"))

PAUSA = 30


def tarefa(*, item, **kwargs) -> dict:
    time.sleep(PAUSA)
    pergunta = item["input"] if isinstance(item, dict) else item.input
    return grafo.executar(pergunta, sessao=f"eval-{uuid.uuid4().hex[:8]}", usuario="avaliador")


def rota_correta(*, output, expected_output, **kwargs):
    from langfuse import Evaluation
    return Evaluation(name="rota_correta", value=float(output["agente"] == expected_output))


def juiz(*, input, output, **kwargs):
    from langfuse import Evaluation
    prompt = catalogo.carregar("juiz")
    resposta = fabrica.criar_modelo(temperatura=0).invoke(
        [SystemMessage(prompt), HumanMessage(
            f"Pergunta: {input}\n\n"
            f"Fontes que o chatbot consultou: {', '.join(output['fontes']) or 'nenhuma'}\n\n"
            f"Resposta do chatbot:\n{output['resposta']}"
        )]
    )
    nota = ler_json(resposta.content)
    return Evaluation(name="nota_juiz", value=float(nota.get("nota", 0)), comment=nota.get("comentario", ""))


def avaliar_local() -> None:
    acertos, notas = 0, []
    for caso in CASOS:
        saida = tarefa(item=caso)
        rota = rota_correta(output=saida, expected_output=caso["expected_output"]).value
        nota = juiz(input=caso["input"], output=saida).value
        acertos, notas = acertos + rota, notas + [nota]
        print(f"{'✔' if rota else '✘'} {caso['input'][:50]:50} rota={saida['agente']:13} juiz={nota:.1f}")
    print(f"\nRoteador: {acertos:.0f}/{len(CASOS)} certas | Nota média do juiz: {sum(notas) / len(notas):.2f}")


if __name__ == "__main__":
    if settings.langfuse_ativo:
        from app.llm.observabilidade import cliente_langfuse
        resultado = cliente_langfuse().run_experiment(
            name="finbot-roteamento", data=CASOS, task=tarefa, evaluators=[rota_correta, juiz],
            max_concurrency=1,
        )
        print(resultado.format())
    else:
        avaliar_local()
