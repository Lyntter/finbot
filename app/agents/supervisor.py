from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from app.agents.grafo import especialista
from app.llm import fabrica
from app.prompts import catalogo
from app.tools.conhecimento import buscar_documentos
from app.tools.mercado import FERRAMENTAS_MERCADO
from app.utils.json_seguro import ler_json

MAX_RODADAS = 3


class EstadoSupervisor(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    perfil: str
    fontes: list[str]
    proximo: str
    rodadas: int


def supervisor(estado: EstadoSupervisor) -> dict:
    rodadas = estado.get("rodadas", 0)
    if rodadas >= MAX_RODADAS:
        return {"proximo": "fim"}
    prompt = catalogo.obter("supervisor")
    resposta = fabrica.criar_modelo(temperatura=0).invoke([SystemMessage(prompt.compile())] + estado["messages"])
    proximo = ler_json(resposta.content).get("proximo", "fim")
    return {"proximo": proximo if proximo in ("mercado", "conhecimento") else "fim", "rodadas": rodadas + 1}


def sintetizar(estado: EstadoSupervisor) -> dict:
    pergunta = next(m.content for m in reversed(estado["messages"]) if isinstance(m, HumanMessage))
    partes = [f"[{m.name}] {m.content}" for m in estado["messages"] if isinstance(m, AIMessage) and m.name]
    resposta = fabrica.criar_modelo().invoke([
        SystemMessage(catalogo.carregar("sistema").replace("{{perfil}}", estado.get("perfil", ""))),
        HumanMessage(f"Pergunta: {pergunta}\n\nRespostas dos especialistas:\n" + "\n\n".join(partes)
                     + "\n\nEscreva UMA resposta final, curta, juntando as informações."),
    ])
    return {"messages": [AIMessage(content=resposta.content, name="supervisor")]}


def montar_supervisor():
    g = StateGraph(EstadoSupervisor)
    g.add_node("supervisor", supervisor)
    g.add_node("mercado", especialista("mercado", "mercado", FERRAMENTAS_MERCADO))
    g.add_node("conhecimento", especialista("conhecimento", "conhecimento", [buscar_documentos]))
    g.add_node("sintetizar", sintetizar)
    g.add_edge(START, "supervisor")
    g.add_conditional_edges("supervisor", lambda e: e["proximo"],
                            {"mercado": "mercado", "conhecimento": "conhecimento", "fim": "sintetizar"})
    g.add_edge("mercado", "supervisor")
    g.add_edge("conhecimento", "supervisor")
    g.add_edge("sintetizar", END)
    return g.compile()


if __name__ == "__main__":
    grafo = montar_supervisor()
    print(grafo.get_graph().draw_mermaid())
    saida = grafo.invoke({"messages": [HumanMessage("Qual a Selic hoje e como funciona o IR do Tesouro Direto?")]})
    print(saida["messages"][-1].content)
