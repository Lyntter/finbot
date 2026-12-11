from fastapi import APIRouter

from app.api.schemas import Mensagem, Pergunta, Resposta
from app.api.schemas import Perfil
from app.config.settings import settings
from app.servicos import chat

router = APIRouter()


@router.get("/saude")
def saude():
    return {"status": "ok", "provedor": settings.llm_provedor, "modelo": settings.modelo}


@router.post("/chat", response_model=Resposta)
def perguntar(p: Pergunta):
    return chat.perguntar(p.mensagem, p.sessao, p.usuario)


@router.get("/sessoes/{sessao}/mensagens", response_model=list[Mensagem])
def mensagens(sessao: str):
    return chat.historico(sessao)


@router.get("/usuarios/{usuario}/conversas")
def conversas(usuario: str):
    return chat.listar_conversas(usuario)


@router.get("/usuarios/{usuario}/perfil")
def ver_perfil(usuario: str):
    return chat.obter_perfil(usuario)


@router.put("/usuarios/{usuario}/perfil")
def salvar_perfil(usuario: str, perfil: Perfil):
    return chat.salvar_perfil(usuario, perfil.model_dump())


@router.get("/grafo")
def desenho_do_grafo():
    from app.agents.grafo import montar_grafo
    return {"mermaid": montar_grafo().get_graph(xray=True).draw_mermaid()}
