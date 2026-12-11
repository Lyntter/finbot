import pytest

from app.agents import grafo


@pytest.mark.parametrize("rota, ferramenta", [("mercado", "tool:indicadores_economicos"), ("conhecimento", "tool:buscar_documentos")])
def test_router_leva_ao_especialista(falso, rota, ferramenta):
    falso.rota = rota
    saida = grafo.executar("O que é marcação a mercado no Tesouro Direto?", sessao=f"r-{rota}")
    assert saida["agente"] == rota
    assert falso.chamadas[:2] == ["roteador", ferramenta]
    assert saida["fontes"]


def test_rota_invalida_vira_conversa(falso):
    falso.rota = "astrologia"
    assert grafo.executar("Qual meu signo?", sessao="r-x")["agente"] == "conversa"


def test_subgrafo_nao_suja_o_historico_principal(falso):
    falso.rota = "mercado"
    grafo.executar("Selic hoje?", sessao="r-limpo")
    estado = grafo.grafo().get_state({"configurable": {"thread_id": "r-limpo"}})
    tipos = [m.type for m in estado.values["messages"]]
    assert tipos == ["human", "ai"]


def test_api_mostra_agente_e_grafo(api, falso):
    falso.rota = "conhecimento"
    r = api.post("/chat", json={"mensagem": "O que é FGC?", "sessao": "r-api"}).json()
    assert r["agente"] == "conhecimento"
    assert "classificar" in api.get("/grafo").json()["mermaid"]


def test_supervisor_delega_e_sintetiza(falso):
    from langchain_core.messages import HumanMessage

    from app.agents.supervisor import montar_supervisor
    saida = montar_supervisor().invoke({"messages": [HumanMessage("Selic hoje e IR do Tesouro?")]})
    assert [c for c in falso.chamadas if c == "supervisor"] == ["supervisor"] * 3
    assert saida["messages"][-1].name == "supervisor"
    assert {"mercado", "conhecimento"} <= {m.name for m in saida["messages"]}


def test_especialista_recebe_o_perfil(falso):
    from app.repository import perfis
    perfis.salvar_perfil("ana", {"nome": "Ana", "experiencia": "iniciante"})
    falso.rota = "conhecimento"
    sistemas = []
    original = type(falso)._registrar

    def registra(self, evento, mensagens):
        sistemas.append(mensagens[0].content)
        original(self, evento, mensagens)
    mp = pytest.MonkeyPatch()
    mp.setattr(type(falso), "_registrar", registra)
    try:
        grafo.executar("O que é CDI?", sessao="r-perfil", usuario="ana")
    finally:
        mp.undo()
    do_especialista = [s for s in sistemas if "CONHECIMENTO" in s]
    assert do_especialista and "iniciante" in do_especialista[0]
