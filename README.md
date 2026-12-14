# FinBot

Assistente educacional para aprender conceitos sobre investimentos no Brasil. Este projeto está sendo desenvolvido passo a passo como parte das aulas.

## Links do projeto

| O quê | Link |
|---|---|
| Chat publicado (Streamlit Cloud) | https://finbot-lyntter.streamlit.app |
| API publicada (Render) | https://finbot-api-ltca.onrender.com |
| Documentação da API | https://finbot-api-ltca.onrender.com/docs |

No plano gratuito, a API "dorme" depois de um tempo sem uso: a primeira pergunta pode demorar cerca de 1 minuto.

## Etapa atual

Na Aula 7, fechamos o projeto. O FinBot ganhou um quarto especialista, o simulador, que calcula quanto um valor rende em CDB, Tesouro Selic e poupança já descontando o imposto. Quem faz a conta é o Python, com as taxas do dia do Banco Central; o LLM só entende a pergunta e explica o resultado. Também entrou um revisor: toda resposta de mercado, conhecimento ou simulador passa por ele antes de chegar ao usuário, para tirar recomendação de compra ou venda, arrumar a citação das fontes e deixar um único aviso no final. A conversa vai direto, sem revisor.

Para medir se o FinBot funciona, criamos uma avaliação (`python -m scripts.avaliar`) que roda uma lista de perguntas e dá duas notas: se o roteador escolheu o especialista certo e uma nota de 0 a 1 dada por outro LLM (o juiz). No meu computador os prompts usam o rótulo `latest` do Langfuse, e no Render continuam com `production`, assim dá para testar uma versão nova sem mexer no app no ar.

## Resultado da avaliação

Rodadas feitas em 11/12/2026, com o Langfuse ativo (cada rodada fica salva como experimento `finbot-roteamento`):

| Rodada | Roteador | Nota média do juiz |
|---|---|---|
| Versão A: 10 casos do roteiro | 10/10 | 0,89 |
| Versão B: roteador sem a linha do simulador (teste de regressão, só no `latest`) | 8/10 | 0,95 |
| Com a minha melhoria: 13 casos | 13/13 | 0,87 |

Na versão B, as duas perguntas de simulação foram parar em mercado e em conhecimento, e o LLM fez a conta de cabeça, sem descontar o imposto. Mesmo assim o juiz deu notas altas para essas respostas: quem pegou o problema foi a nota do roteador. Depois do teste, a versão boa do roteador foi publicada de novo.

## Melhoria escolhida

Escolhi o Desafio 1 da Aula 7: acrescentei à avaliação três casos que representam problemas que já tínhamos visto nas aulas anteriores ("Qual a capital da França?", "Meu nome é Ana e sou iniciante" e a pergunta composta "Qual a Selic hoje e como funciona o IR do Tesouro Direto?"). Escolhi essa porque é pequena e mexe só no que esta aula criou: uma avaliação que só tem casos fáceis dá uma falsa segurança.

O que aconteceu: a capital da França foi para conversa e o FinBot recusou, então nessa rodada o roteador acertou. O caso da Ana também foi para conversa. Na pergunta composta o roteador escolheu mercado, que é o esperado, mas a resposta trouxe só a Selic e disse que não responde a parte do imposto. O juiz deu 0,5 para essa resposta. É o caso que mostra por que existem os dois avaliadores: a rota estava certa, e só o juiz percebeu que a resposta ficou pela metade.

## Requisitos

- Python 3.12
- Uma chave de API da Groq

## Como configurar no Windows

Abra o projeto no VS Code e, no terminal integrado, confirme que está na pasta principal `finbot`. Execute os comandos abaixo, um de cada vez:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Depois, abra o arquivo `.env` no VS Code e preencha `GROQ_API_KEY` com sua chave da Groq. Não compartilhe essa chave e não a coloque neste README.

## Como executar

Com o ambiente virtual ativado e o `.env` configurado, rode no terminal integrado:

```powershell
python -m scripts.chat_terminal
```

Digite `sair` para encerrar a conversa.

## Como executar os testes

Com o ambiente virtual ativado, rode:

```powershell
pytest -v
```

## Segurança

O arquivo `.env` contém chaves privadas e não deve ser enviado ao GitHub. O arquivo `.env.example` contém apenas o modelo das configurações e pode ser publicado.

## Próximas etapas

A Aula 7 foi a última do projeto. Se eu continuar o FinBot, as próximas ideias da lista da professora seriam o 👍/👎 no chat enviado como nota para o Langfuse e mostrar a resposta aparecendo aos poucos (streaming).
