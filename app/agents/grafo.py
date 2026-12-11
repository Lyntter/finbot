from functools import lru_cache
from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage, HumanMessage
from langchain_core.messages import AIMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from app.agents.base import criar_agente, fontes_do_turno
from app.agents.chatbot import no_chatbot
from app.llm import fabrica
from app.llm.observabilidade import callbacks, config_prompt, rastrear
from app.prompts import catalogo
from app.repository import checkpointer, conversas, perfis
from app.tools.conhecimento import buscar_documentos
from app.tools.mercado import FERRAMENTAS_MERCADO
from app.tools.simulador import simular_investimento
from app.utils.mensagens import conversa_limpa
from app.utils.json_seguro import ler_json


class EstadoChat(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    perfil: str
    rota: str
    motivo: str
    fontes: list[str]


def especialista(nome: str, nome_prompt: str, ferramentas: list):
    agente = criar_agente(nome, nome_prompt, ferramentas)

    def no(estado: EstadoChat) -> dict:
        entrada = conversa_limpa(estado["messages"])
        saida = agente.invoke({"messages": entrada, "perfil": estado.get("perfil", "")})
        novas = saida["messages"][len(entrada):]
        return {"messages": [AIMessage(content=novas[-1].content, name=nome)], "fontes": fontes_do_turno(novas)}

    return no


ROTAS = {
    "mercado": especialista("mercado", "mercado", FERRAMENTAS_MERCADO),
    "conhecimento": especialista("conhecimento", "conhecimento", [buscar_documentos]),
    "simulador": especialista("simulador", "simulador", [simular_investimento]),
    "conversa": no_chatbot,
}


def classificar(estado: EstadoChat) -> dict:
    prompt = catalogo.obter("roteador")
    mensagens = [SystemMessage(prompt.compile())] + conversa_limpa(estado["messages"], limite=4)
    resposta = fabrica.criar_modelo(temperatura=0).invoke(mensagens, config=config_prompt(prompt))
    decisao = ler_json(resposta.content)
    rota = decisao.get("rota")
    if rota not in ROTAS:
        rota = "conversa"
    return {"rota": rota, "motivo": decisao.get("motivo", "")}


def escolher_rota(estado: EstadoChat) -> str:
    return estado["rota"]


def revisor(estado: EstadoChat) -> dict:
    ultima = estado["messages"][-1]
    pergunta = next(m.content for m in reversed(estado["messages"]) if isinstance(m, HumanMessage))
    prompt = catalogo.obter("revisor")
    resposta = fabrica.criar_modelo(temperatura=0).invoke(
        [SystemMessage(prompt.compile()), HumanMessage(f"Pergunta: {pergunta}\n\nResposta do especialista:\n{ultima.content}")],
        config=config_prompt(prompt),
    )
    return {"messages": [AIMessage(content=resposta.content, name=ultima.name, id=ultima.id)]}


def montar_grafo(memoria=None):
    g = StateGraph(EstadoChat)
    g.add_node("classificar", classificar)
    for nome, no in ROTAS.items():
        g.add_node(nome, no)
    g.add_edge(START, "classificar")
    g.add_conditional_edges("classificar", escolher_rota, list(ROTAS))
    g.add_node("revisor", revisor)
    for nome in ("mercado", "conhecimento", "simulador"):
        g.add_edge(nome, "revisor")
    g.add_edge("revisor", END)
    g.add_edge("conversa", END)
    return g.compile(checkpointer=memoria)


@lru_cache
def grafo():
    return montar_grafo(checkpointer.criar_checkpointer())


def executar(pergunta: str, sessao: str, usuario: str = "anonimo") -> dict:
    config = {"configurable": {"thread_id": sessao}, "callbacks": callbacks()}
    entrada = {"messages": [HumanMessage(pergunta)], "perfil": perfis.texto_perfil(usuario)}
    entrada |= {"rota": "", "fontes": []}
    with rastrear(sessao, usuario):
        estado = grafo().invoke(entrada, config)
    conversas.registrar(sessao, usuario, pergunta)

    final = estado["messages"][-1]
    return {"resposta": final.content, "agente": estado["rota"], "fontes": estado.get("fontes", []),
            "motivo": estado.get("motivo", "")}


def historico(sessao: str) -> list[dict]:
    estado = grafo().get_state({"configurable": {"thread_id": sessao}})
    mensagens = estado.values.get("messages", []) if estado else []
    return [
        {"papel": "user" if m.type == "human" else "assistant", "conteudo": m.content, "agente": m.name}
        for m in conversa_limpa(mensagens, limite=1000)
    ]


if __name__ == "__main__":
    print(montar_grafo().get_graph(xray=True).draw_mermaid())
