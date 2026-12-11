import pytest

from app.agents import grafo
from app.tools.simulador import aliquota_ir, simular, simular_investimento


@pytest.mark.parametrize("dias, esperado", [(90, 0.225), (200, 0.20), (500, 0.175), (900, 0.15)])
def test_tabela_regressiva(dias, esperado):
    assert aliquota_ir(dias) == esperado


def test_conta_do_cdb():
    r = simular(1000, 12, 100, cdi_aa=10.0, selic_aa=10.0)
    assert r["CDB 100% do CDI"] == {"valor_bruto": 1100.0, "imposto_renda": 17.5, "valor_liquido": 1082.5}
    assert r["Poupança (isenta)"]["imposto_renda"] == 0


def test_ferramenta_usa_taxas_atuais(falso):
    r = simular_investimento.invoke({"valor": 1000, "meses": 24, "percentual_cdi": 110})
    assert r["parametros"]["cdi_aa"] == 14.9 and r["parametros"]["aliquota_ir"] == "15.0%"


def test_simulador_passa_pelo_revisor(falso):
    falso.rota = "simulador"
    saida = grafo.executar("Quanto rendem 1000 reais em 2 anos?", sessao="sim1")
    assert saida["agente"] == "simulador"
    assert falso.chamadas == ["roteador", "tool:simular_investimento", "resposta", "revisor"]
    assert saida["resposta"].endswith("_aviso_")
    estado = grafo.grafo().get_state({"configurable": {"thread_id": "sim1"}})
    assert len(estado.values["messages"]) == 2


def test_conversa_nao_passa_pelo_revisor(falso):
    falso.rota = "conversa"
    grafo.executar("Oi!", sessao="sim2")
    assert "revisor" not in falso.chamadas


def test_avaliacao_local(falso, capsys, monkeypatch):
    from scripts import avaliar
    monkeypatch.setattr(avaliar, "CASOS", avaliar.CASOS[:2])
    monkeypatch.setattr(avaliar, "PAUSA", 0)
    falso.rota = "mercado"
    avaliar.avaliar_local()
    assert "Roteador: 2/2" in capsys.readouterr().out


@pytest.mark.parametrize("meses, aliquota", [(6, "20.0%"), (12, "17.5%"), (24, "15.0%")])
def test_prazo_em_dias_corridos(meses, aliquota):
    assert simular(1000, meses, 100, cdi_aa=10.0, selic_aa=10.0)["parametros"]["aliquota_ir"] == aliquota
