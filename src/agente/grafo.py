"""EXERCÍCIO das tarefas 2, 3 e 4. Você volta a este arquivo nas tarefas 6 e 11 a 15.

Mantenha os nomes e as assinaturas: os testes dependem deles. O resto é seu.
"""

from __future__ import annotations

from typing import Any, TypedDict

from .modelos import Chamado, Classificador, Decisao


class Estado(TypedDict, total=False):
    """O que o checkpointer salva. Use só dicionários, listas, textos e números."""

    chamado: Chamado
    exemplos: list[dict]  # tarefa 6
    decisao: Decisao


def config_do_chamado(chamado_id: str, callbacks: list | None = None) -> dict:
    """PRONTO. Um chamado é uma thread. Na tarefa 15, acrescente aqui os metadados do Langfuse."""
    return {"configurable": {"thread_id": chamado_id}, "callbacks": callbacks or []}


def construir_grafo(checkpointer, classificador: Classificador, helpdesk,
                    memoria=None, controle=None) -> Any:
    """Monta e compila o grafo.

    Tarefa 2: classificar e depois agir. Com confiança >= LIMIAR_CONFIANCA, chama
    `helpdesk.responder`; abaixo disso, `helpdesk.escalar`.
    Tarefa 6: se houver `memoria`, busca correções antes de classificar e as passa em `exemplos`.
    Tarefas 11 a 13: se houver `controle`, respeita parada, limite de gasto e aprovação humana.
    """
    raise NotImplementedError("Tarefa 2: monte o grafo em src/agente/grafo.py")


def processar(grafo, chamado: Chamado, callbacks: list | None = None) -> dict:
    """Leva um chamado até o fim, ou até a próxima pausa. Pode ser chamada várias vezes.

    Há três situações, e quem as distingue é o estado salvo no checkpointer:
    - chamado novo: começa do início;
    - chamado interrompido no meio: continua de onde parou, sem classificar de novo;
    - chamado já concluído: devolve o resultado, sem agir de novo.
    """
    raise NotImplementedError("Tarefa 2: implemente processar em src/agente/grafo.py")
