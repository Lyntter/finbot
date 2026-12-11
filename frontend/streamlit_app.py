import base64
import os
import uuid
from html import escape
from pathlib import Path
from urllib.parse import quote

import requests
import streamlit as st


def config(nome: str, padrao: str) -> str:
    try:
        return os.getenv(nome) or st.secrets.get(nome, padrao)
    except Exception:
        return padrao


PASTA = Path(__file__).parent
API_URL = config("API_URL", "http://127.0.0.1:8000").rstrip("/")
TEMPO_LIMITE = 120
AVATAR = "data:image/svg+xml;base64," + base64.b64encode((PASTA / "assets/finbot.svg").read_bytes()).decode()


def api(metodo: str, caminho: str, **kwargs):
    resposta = requests.request(metodo, f"{API_URL}{caminho}", timeout=TEMPO_LIMITE, **kwargs)
    resposta.raise_for_status()
    return resposta.json()


def nova_conversa():
    st.session_state.sessao = str(uuid.uuid4())
    st.session_state.mensagens = []


def trocar_usuario():
    usuario = st.session_state.usuario_digitado.strip()
    if not usuario:
        st.session_state.usuario_digitado = st.session_state.usuario_ativo
        return
    if usuario != st.session_state.usuario_ativo:
        st.session_state.usuario_ativo = usuario
        nova_conversa()


def abrir_conversa(sessao: str):
    try:
        mensagens = api("GET", f"/sessoes/{quote(sessao, safe='')}/mensagens")
        st.session_state.sessao = sessao
        st.session_state.mensagens = mensagens
    except requests.RequestException:
        st.session_state.aviso = "Não consegui abrir essa conversa. Tente novamente em instantes."


def mostrar(mensagem: dict):
    papel = mensagem["papel"]
    with st.chat_message(papel, avatar=AVATAR if papel == "assistant" else None):
        if papel == "user":
            texto = escape(mensagem["conteudo"]).replace("\n", "<br>")
            st.html(f'<div class="finbot-user">{texto}</div>')
        else:
            st.markdown(mensagem["conteudo"])
            if mensagem.get("agente"):
                motivo = f" · {mensagem['motivo']}" if mensagem.get("motivo") else ""
                fontes = f" · fontes: {', '.join(mensagem['fontes'])}" if mensagem.get("fontes") else ""
                st.caption(f"agente: **{mensagem['agente']}**{motivo}{fontes}")


st.set_page_config(page_title="FinBot · Seu chat financeiro", page_icon="💲", initial_sidebar_state="expanded")

fonte = base64.b64encode((PASTA / "assets/RussoOne-Regular.ttf").read_bytes()).decode()
estilo = (PASTA / "estilo.css").read_text(encoding="utf-8").replace("FONTE_RUSSO_ONE", fonte)
st.markdown(f"<style>{estilo}</style>", unsafe_allow_html=True)

if "usuario_ativo" not in st.session_state:
    st.session_state.usuario_ativo = "aluno1"
    st.session_state.usuario_digitado = "aluno1"
    nova_conversa()
elif "sessao" not in st.session_state:
    nova_conversa()

with st.sidebar:
    st.html(
        f'<div class="finbot-brand"><img src="{AVATAR}" alt="">'
        '<div><strong>FinBot</strong></div></div>',
    )
    st.markdown('<div class="finbot-section">SEU ESPAÇO</div>', unsafe_allow_html=True)
    st.text_input(
        "Seu usuário",
        key="usuario_digitado",
        on_change=trocar_usuario,
        help="Digite seu identificador e pressione Enter. Use sempre a mesma escrita para recuperar seu perfil e suas conversas.",
    )
    usuario = st.session_state.usuario_ativo
    caminho_usuario = quote(usuario, safe="")
    disponivel = True
    try:
        with st.spinner("Carregando seu espaço..."):
            perfil = api("GET", f"/usuarios/{caminho_usuario}/perfil")
            conversas = api("GET", f"/usuarios/{caminho_usuario}/conversas")
    except requests.RequestException:
        perfil, conversas, disponivel = {}, [], False
        st.warning("O FinBot está se conectando. Tente recarregar a página em instantes.")

    with st.expander("Meu perfil", expanded=not bool(perfil.get("nome"))):
        st.caption("Conte um pouco sobre você para receber exemplos mais próximos do seu objetivo.")
        with st.form(f"perfil_{usuario}"):
            nome = st.text_input("Nome", perfil.get("nome", ""), key=f"nome_{usuario}")
            objetivo = st.text_input(
                "Objetivo", perfil.get("objetivo", ""), placeholder="Ex.: aprender a investir", key=f"objetivo_{usuario}"
            )
            niveis = ["", "iniciante", "intermediário", "avançado"]
            atual = perfil.get("experiencia", "")
            experiencia = st.selectbox(
                "Experiência", niveis, index=niveis.index(atual) if atual in niveis else 0,
                format_func=lambda nivel: nivel.capitalize() if nivel else "Selecione seu nível",
                key=f"experiencia_{usuario}",
            )
            if st.form_submit_button("Salvar perfil", use_container_width=True, disabled=not disponivel):
                try:
                    api("PUT", f"/usuarios/{caminho_usuario}/perfil",
                        json={"nome": nome, "objetivo": objetivo, "experiencia": experiencia})
                    st.success("Perfil salvo!")
                except requests.RequestException:
                    st.error("Não consegui salvar seu perfil agora. Tente novamente.")

    st.markdown('<div class="finbot-section">SUAS CONVERSAS</div>', unsafe_allow_html=True)
    st.button(
        "Nova conversa", icon=":material/add:", type="primary", use_container_width=True,
        on_click=nova_conversa, key="nova_conversa",
    )
    if not conversas and disponivel:
        st.caption("Suas conversas vão aparecer aqui. Comece pela primeira pergunta.")
    for conversa in conversas:
        ativa = conversa["sessao"] == st.session_state.sessao
        st.button(
            conversa["titulo"], key=f"conversa_{conversa['sessao']}",
            icon=":material/chat_bubble_outline:", type="primary" if ativa else "secondary",
            help=conversa["titulo"], use_container_width=True,
            on_click=abrir_conversa, args=(conversa["sessao"],),
        )
    st.markdown(
        '<div class="finbot-sidebar-footer">Aprendizado, uma conversa por vez.<br>'
        'Conteúdo educacional, sem recomendação de compra ou venda.</div>',
        unsafe_allow_html=True,
    )

st.html(
    f'<div class="finbot-header"><img src="{AVATAR}" alt="Ícone financeiro do FinBot">'
    '<div><div class="finbot-header-title" role="heading" aria-level="1">FinBot</div>'
    '<p>Seu chat para entender melhor os investimentos.</p></div></div>',
)

if aviso := st.session_state.pop("aviso", None):
    st.warning(aviso)

pergunta_sugerida = None
boas_vindas = st.empty()
if not st.session_state.mensagens:
    with boas_vindas.container():
        st.markdown(
            f'<div class="finbot-welcome"><img src="{AVATAR}" alt="">'
            '<h2>Vamos falar sobre seu dinheiro?</h2>'
            '<p>De CDI a fundos imobiliários, tire suas dúvidas com explicações simples e exemplos do dia a dia.</p></div>',
            unsafe_allow_html=True,
        )
        sugestoes = ["O que é CDI?", "Como funciona o Tesouro Direto?", "O que são FIIs?"]
        for indice, (coluna, sugestao) in enumerate(zip(st.columns(3), sugestoes)):
            with coluna:
                if st.button(sugestao, key=f"sugestao_{indice}", use_container_width=True, disabled=not disponivel):
                    pergunta_sugerida = sugestao

for mensagem in st.session_state.mensagens:
    mostrar(mensagem)

pergunta_digitada = st.chat_input("Escreva sua dúvida sobre investimentos...", disabled=not disponivel)
if pergunta := pergunta_digitada or pergunta_sugerida:
    boas_vindas.empty()
    mensagem_usuario = {"papel": "user", "conteudo": pergunta}
    st.session_state.mensagens.append(mensagem_usuario)
    mostrar(mensagem_usuario)
    with st.chat_message("assistant", avatar=AVATAR):
        with st.spinner("FinBot está escrevendo..."):
            try:
                resposta = api("POST", "/chat", json={
                    "mensagem": pergunta, "sessao": st.session_state.sessao, "usuario": usuario,
                })
                mensagem = {
                    "papel": "assistant", "conteudo": resposta["resposta"],
                    "agente": resposta.get("agente"), "fontes": resposta.get("fontes", []),
                    "motivo": resposta.get("motivo", ""),
                }
            except requests.RequestException:
                mensagem = {
                    "papel": "assistant",
                    "conteudo": "Não consegui responder agora. Tente novamente em instantes.",
                }
            st.markdown(mensagem["conteudo"])
    st.session_state.mensagens.append(mensagem)
    st.rerun()
