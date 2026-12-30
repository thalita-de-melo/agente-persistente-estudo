"""Tarefas 7 a 9. Pronto quando: ele trabalha um dia inteiro sem você iniciar nada.

O dia aqui é simulado: 1.440 ticks, um por minuto, com relógio falso.
"""

from datetime import date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from langgraph.checkpoint.memory import InMemorySaver

from agente.classificador import ClassificadorDeRegras
from agente.grafo import construir_grafo, processar
from agente.helpdesk import FUSO, Helpdesk
from agente.modelos import carregar_gabarito, carregar_jsonl
from agente.servico import Servico, criar_app
from apoio.dubles import Relogio, chamado

DIA = date(2027, 1, 11)
TOKEN = {"X-Webhook-Token": "segredo"}


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def helpdesk(tmp_path, relogio):
    return Helpdesk(tmp_path / "h.db", relogio)


@pytest.fixture
def webhook(helpdesk):
    return TestClient(criar_app(helpdesk, "segredo"))


def test_webhook_aceita_e_so_enfileira(webhook, helpdesk):
    assert webhook.post("/webhook/chamados", json=chamado(), headers=TOKEN).status_code == 202
    assert [c["id"] for c in helpdesk.pendentes()] == ["T-1"]


def test_webhook_repetido_nao_duplica(webhook, helpdesk):
    for _ in range(2):
        assert webhook.post("/webhook/chamados", json=chamado(), headers=TOKEN).status_code == 202
    assert len(helpdesk.pendentes()) == 1


@pytest.mark.parametrize("cabecalho", [{}, {"X-Webhook-Token": "errado"}])
def test_webhook_sem_token_certo(webhook, helpdesk, cabecalho):
    assert webhook.post("/webhook/chamados", json=chamado(), headers=cabecalho).status_code == 401
    assert helpdesk.pendentes() == []


def test_webhook_com_corpo_invalido(webhook):
    assert webhook.post("/webhook/chamados", json={"id": "T-1"}, headers=TOKEN).status_code == 422


def test_relatorio_mede_a_meta(helpdesk):
    servico = Servico(helpdesk, processar=lambda c: None)
    vazio = servico.relatorio(DIA)
    assert (vazio["total"], vazio["acerto"], vazio["meta_atingida"]) == (0, None, None)

    for n in range(10):
        agir = helpdesk.escalar if n == 0 else helpdesk.responder
        agir(f"T-{n}", "rede", "ok")
        helpdesk.revisar(f"T-{n}", "rede" if n < 9 else "financeiro")
    assert servico.relatorio(DIA) == {
        "dia": "2027-01-11", "total": 10, "respondidos": 9, "escalados": 1,
        "revisados": 10, "acerto": 0.9, "meta_atingida": True,
    }
    helpdesk.revisar("T-0", "acesso")
    assert servico.relatorio(DIA)["meta_atingida"] is False
    assert servico.relatorio(DIA + timedelta(days=1))["total"] == 0


def test_uma_falha_nao_para_a_fila_e_volta_depois(helpdesk, relogio):
    tentativas = []

    def instavel(c):
        tentativas.append(c["id"])
        if c["id"] == "T-1" and tentativas.count("T-1") < 3:
            raise ConnectionError("modelo fora do ar")
        helpdesk.responder(c["id"], "rede", "ok", chave=c["id"])

    helpdesk.adicionar(chamado("T-1"))
    helpdesk.adicionar(chamado("T-2"))
    servico = Servico(helpdesk, instavel)
    servico.tick(relogio())
    assert [c["id"] for c in helpdesk.pendentes()] == ["T-1"]
    servico.tick(relogio())
    servico.tick(relogio())
    assert helpdesk.pendentes() == []


def test_trabalha_um_dia_inteiro_sozinho(tmp_path, relogio, helpdesk, webhook):
    chamados, gabarito = carregar_jsonl("chamados.jsonl"), carregar_gabarito()
    checkpointer = InMemorySaver()  # só o serviço reinicia; quem testa a queda é test_estado.py

    def novo_servico():
        h = Helpdesk(tmp_path / "h.db", relogio)
        grafo = construir_grafo(checkpointer, ClassificadorDeRegras(), h)
        return Servico(h, lambda c: processar(grafo, c))

    servico, inicio = novo_servico(), relogio.agora
    for minuto in range(24 * 60):
        relogio.agora = inicio + timedelta(minutes=minuto)
        # Um chamado a cada 20 minutos, das 8h às 0h20.
        if minuto >= 480 and minuto % 20 == 0 and (n := (minuto - 480) // 20) < len(chamados):
            webhook.post("/webhook/chamados", json=chamados[n], headers=TOKEN)
            helpdesk.revisar(chamados[n]["id"], gabarito[chamados[n]["id"]])
        if minuto in (700, 1100):  # reinício no meio do dia, antes e depois do relatório
            servico = novo_servico()
        servico.tick(relogio.agora)
        if minuto == 18 * 60 - 1:
            assert helpdesk.ler_relatorio(DIA) is None, "O relatório saiu antes das 18h."

    recebidos = (24 * 60 - 480) // 20
    assert helpdesk.pendentes() == []
    assert len(helpdesk.acoes()) == recebidos
    relatorio = helpdesk.ler_relatorio(DIA)
    assert relatorio["total"] == 31  # 8h, 8h20, ..., 18h
    assert relatorio["meta_atingida"] is False  # as regras acertam menos de 90%
