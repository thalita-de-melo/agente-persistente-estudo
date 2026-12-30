"""Processo separado que atende a fila. O teste o derruba e depois o inicia de novo."""

import sys
from pathlib import Path

from langgraph.checkpoint.postgres import PostgresSaver

from agente.grafo import construir_grafo, processar
from agente.helpdesk import Helpdesk
from apoio.dubles import ClassificadorComDiario, HelpdeskQueCai


def main(pasta, url, cair_em="", momento=""):
    pasta = Path(pasta)
    banco = pasta / "helpdesk.db"
    helpdesk = HelpdeskQueCai(banco, cair_em, momento) if cair_em else Helpdesk(banco)
    with PostgresSaver.from_conn_string(url) as checkpointer:
        grafo = construir_grafo(checkpointer, ClassificadorComDiario(pasta / "diario.txt"), helpdesk)
        for chamado in helpdesk.pendentes():
            processar(grafo, chamado)
        # Repete tudo de propósito: um chamado concluído não pode gerar outra ação.
        import json
        for linha in helpdesk._executar("SELECT corpo FROM chamados ORDER BY rowid"):
            processar(grafo, json.loads(linha["corpo"]))


if __name__ == "__main__":
    main(*sys.argv[1:])
