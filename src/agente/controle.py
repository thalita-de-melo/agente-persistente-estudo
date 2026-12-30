"""EXERCÍCIO das tarefas 11 a 16: limites, aprovação humana, avaliação e evidências."""

from __future__ import annotations

from dataclasses import dataclass

from .helpdesk import Helpdesk
from .modelos import CATEGORIAS_SENSIVEIS, Classificador


class AgenteParado(Exception):
    """PRONTO. Alguém apertou o botão de parada."""


class LimiteDeGasto(Exception):
    """PRONTO. O gasto do dia chegou ao limite."""


@dataclass
class Controle:
    """PRONTO. Configuração que `construir_grafo` recebe em `controle`."""

    limite_usd_dia: float = 1.0
    categorias_sensiveis: frozenset[str] = CATEGORIAS_SENSIVEIS
    agente: str = "agente-chamados@0.1.0"


def verificar_parada(helpdesk: Helpdesk) -> None:
    """Lança AgenteParado se `helpdesk.motivo_da_parada()` tiver algum motivo."""
    raise NotImplementedError("Tarefa 12: implemente verificar_parada em src/agente/controle.py")


def verificar_gasto(helpdesk: Helpdesk, controle: Controle) -> None:
    """Lança LimiteDeGasto se o gasto de hoje já alcançou o limite."""
    raise NotImplementedError("Tarefa 13: implemente verificar_gasto")


def decidir_aprovacao(grafo, chamado_id: str, aprovado: bool, por: str) -> dict:
    """Retoma um chamado pausado por `interrupt`, com a decisão e o nome de quem decidiu.

    Aprovado: o agente responde. Recusado: o agente escala.
    """
    raise NotImplementedError("Tarefa 11: implemente decidir_aprovacao")


def avaliar(classificador: Classificador, casos: list[dict], gabarito: dict[str, str], memoria=None) -> dict:
    """Mede o classificador nos casos separados, sem agir e sem gravar nada na memória.

    Devolve total, acerto (0 a 1) e erros, uma lista de {id, esperado, obtido}.
    """
    raise NotImplementedError("Tarefa 14: implemente avaliar")


def evidencias(grafo, helpdesk: Helpdesk, chamado_id: str) -> dict:
    """Responde às cinco perguntas de governança sobre um chamado concluído.

    - agente: qual agente e versão agiu;
    - em_nome_de: em nome de quem;
    - autorizacao: por que a ação foi autorizada. Inclui quem aprovou, se houve aprovação;
    - passos: lista do que ele fez, na ordem, a partir do histórico de checkpoints;
    - como_interromper: a instrução para pará-lo.
    """
    raise NotImplementedError("Tarefa 16: implemente evidencias")
