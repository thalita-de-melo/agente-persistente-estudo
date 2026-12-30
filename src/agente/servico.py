"""EXERCÍCIO das tarefas 7, 8 e 9: o agente trabalha sem ninguém iniciar a conversa."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, time
from typing import Any

from .helpdesk import Helpdesk
from .modelos import Chamado


class Servico:
    def __init__(self, helpdesk: Helpdesk, processar: Callable[[Chamado], Any],
                 hora_relatorio: time = time(18, 0)):
        self.helpdesk = helpdesk
        self.processar = processar
        self.hora_relatorio = hora_relatorio

    def tick(self, agora: datetime) -> None:
        """Um passo do agente. `rodar.py` chama este método a cada poucos segundos.

        - Processa os chamados pendentes. A falha de um não impede os outros nem derruba o serviço,
          e o que falhou volta no próximo tick.
        - A partir de `hora_relatorio`, salva o relatório do dia, uma única vez,
          mesmo que o processo tenha reiniciado.
        """
        raise NotImplementedError("Tarefa 9: implemente tick em src/agente/servico.py")

    def relatorio(self, dia: date) -> dict:
        """Mede a meta. Devolve:

        dia (ISO), total, respondidos, escalados, revisados,
        acerto (acertos / revisados, ou None sem revisões) e
        meta_atingida (acerto >= META_ACERTO, ou None sem revisões).

        O acerto compara a categoria da ação com `helpdesk.revisoes()`.
        """
        raise NotImplementedError("Tarefa 8: implemente relatorio")


def criar_app(helpdesk: Helpdesk, token: str) -> Any:
    """Cria o app FastAPI com `POST /webhook/chamados`.

    - Cabeçalho `X-Webhook-Token` ausente ou errado: 401.
    - Corpo sem os campos de `Chamado`: 422.
    - Válido: coloca na fila e devolve 202 na hora. Quem processa é o tick.
    """
    raise NotImplementedError("Tarefa 7: implemente criar_app")
