"""PRONTO. Liga tudo: `python -m agente.rodar`. Funciona a partir da tarefa 10.

Outros comandos:
  python -m agente.rodar enviar 50 --intervalo 600   envia os chamados ao webhook, um a cada 600 s
  python -m agente.rodar corrigir CH-029 financeiro --por "Seu nome"   grava a correção (tarefa 10)
  python -m agente.rodar decidir CH-029 sim --por "Seu nome"          aprova ou recusa (tarefa 11)
  python -m agente.rodar parar "motivo"              aperta o botão de parada
  python -m agente.rodar religar
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import threading
import time
import urllib.request
from contextlib import contextmanager

from .helpdesk import Helpdesk, agora_sp
from .modelos import CATEGORIAS, carregar_gabarito, carregar_jsonl

URL_WEBHOOK = "http://127.0.0.1:8000/webhook/chamados"


def abrir_helpdesk() -> Helpdesk:
    return Helpdesk(os.environ.get("HELPDESK_DB", "var/helpdesk.db"))


def abrir_memoria():
    from qdrant_client import QdrantClient

    from .embeddings import EmbeddingLexical
    from .memoria import MemoriaCorrecoes

    # Troque aqui o embedding quando for usar o semântico.
    return MemoriaCorrecoes(QdrantClient(url=os.environ["QDRANT_URL"]), EmbeddingLexical())


@contextmanager
def abrir_grafo(helpdesk: Helpdesk):
    from langgraph.checkpoint.postgres import PostgresSaver

    from .classificador import ClassificadorDeRegras
    from .controle import Controle
    from .grafo import construir_grafo

    # Depois das tarefas 11 a 13, defina CONTROLE=1 para ligar aprovação, limite de gasto e parada.
    controle = None
    if os.environ.get("CONTROLE") == "1":
        controle = Controle(limite_usd_dia=float(os.environ.get("LIMITE_USD_DIA", "1")))
    with PostgresSaver.from_conn_string(os.environ["DATABASE_URL"]) as checkpointer:
        checkpointer.setup()
        # Troque aqui o classificador quando escrever o seu com LLM.
        yield construir_grafo(checkpointer, ClassificadorDeRegras(), helpdesk, abrir_memoria(), controle)


def servir() -> None:
    import uvicorn

    from .grafo import processar
    from .servico import Servico, criar_app

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    helpdesk = abrir_helpdesk()

    callbacks = []
    if os.environ.get("LANGFUSE_PUBLIC_KEY"):
        from langfuse.langchain import CallbackHandler

        callbacks.append(CallbackHandler())

    with abrir_grafo(helpdesk) as grafo:
        servico = Servico(helpdesk, lambda chamado: processar(grafo, chamado, callbacks))
        app = criar_app(helpdesk, os.environ["WEBHOOK_TOKEN"])
        threading.Thread(
            target=uvicorn.run, args=(app,), kwargs={"port": 8000, "log_level": "warning"}, daemon=True
        ).start()
        logging.info("Agente no ar. Webhook em %s. Ctrl+C encerra.", URL_WEBHOOK)
        while True:
            servico.tick(agora_sp())
            time.sleep(10)


def enviar(quantos: int, intervalo: float) -> None:
    """Faz o papel do sistema que gera chamados e da pessoa que revisa cada um."""
    helpdesk, gabarito = abrir_helpdesk(), carregar_gabarito()
    for n, chamado in enumerate(carregar_jsonl("chamados.jsonl")[:quantos]):
        if n:
            time.sleep(intervalo)
        pedido = urllib.request.Request(
            URL_WEBHOOK, data=json.dumps(chamado).encode(), method="POST",
            headers={"Content-Type": "application/json", "X-Webhook-Token": os.environ["WEBHOOK_TOKEN"]},
        )
        with urllib.request.urlopen(pedido) as resposta:
            print(chamado["id"], resposta.status)
        helpdesk.revisar(chamado["id"], gabarito[chamado["id"]])


def corrigir(chamado_id: str, categoria: str, por: str) -> None:
    [chamado] = [c for c in carregar_jsonl("chamados.jsonl") if c["id"] == chamado_id]
    abrir_memoria().registrar(chamado, categoria, origem=por, quando=agora_sp())


def decidir(chamado_id: str, aprovado: bool, por: str) -> None:
    from .controle import decidir_aprovacao

    with abrir_grafo(abrir_helpdesk()) as grafo:
        decidir_aprovacao(grafo, chamado_id, aprovado, por)


def main() -> None:
    parser = argparse.ArgumentParser(prog="agente.rodar")
    sub = parser.add_subparsers(dest="comando")
    p = sub.add_parser("enviar")
    p.add_argument("quantos", type=int)
    p.add_argument("--intervalo", type=float, default=1.0)
    p = sub.add_parser("corrigir")
    p.add_argument("chamado_id")
    p.add_argument("categoria", choices=CATEGORIAS)
    p.add_argument("--por", required=True)
    p = sub.add_parser("decidir")
    p.add_argument("chamado_id")
    p.add_argument("decisao", choices=("sim", "nao"))
    p.add_argument("--por", required=True)
    p = sub.add_parser("parar")
    p.add_argument("motivo")
    sub.add_parser("religar")
    args = parser.parse_args()
    if args.comando == "enviar":
        enviar(args.quantos, args.intervalo)
    elif args.comando == "corrigir":
        corrigir(args.chamado_id, args.categoria, args.por)
    elif args.comando == "decidir":
        decidir(args.chamado_id, args.decisao == "sim", args.por)
    elif args.comando == "parar":
        abrir_helpdesk().parar(args.motivo)
    elif args.comando == "religar":
        abrir_helpdesk().religar()
    else:
        try:
            servir()
        except KeyboardInterrupt:
            print("Encerrado.")


if __name__ == "__main__":
    main()
