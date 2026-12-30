"""Tarefas 5 e 6. Pronto quando: um erro corrigido não se repete em um chamado parecido."""

from datetime import datetime, timedelta

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from qdrant_client import QdrantClient

from agente.classificador import ClassificadorDeRegras
from agente.embeddings import EmbeddingLexical
from agente.grafo import construir_grafo, processar
from agente.helpdesk import FUSO, Helpdesk
from agente.memoria import MemoriaCorrecoes
from apoio.dubles import ClassificadorFixo, chamado

DIA = datetime(2027, 1, 11, 10, 0, tzinfo=FUSO)
COBRANCA = chamado("T-1", "Internet cobrada em dobro", "A operadora cobrou a internet da filial duas vezes no mês.")
PARECIDO = chamado("T-2", "Internet da filial cobrada duas vezes", "A operadora cobrou em dobro neste mês.")
DIFERENTE = chamado("T-3", "Sem internet", "A internet do depósito caiu agora cedo.")


@pytest.fixture
def cliente():
    return QdrantClient(":memory:")


@pytest.fixture
def memoria(cliente):
    return MemoriaCorrecoes(cliente, EmbeddingLexical())


def test_guarda_origem_e_data(memoria):
    memoria.registrar(COBRANCA, "financeiro", origem="Bento Farias", quando=DIA)
    [correcao] = memoria.buscar(PARECIDO)
    assert correcao["chamado_id"] == "T-1"
    assert correcao["categoria"] == "financeiro"
    assert correcao["origem"] == "Bento Farias"
    assert datetime.fromisoformat(correcao["data"]) == DIA
    assert "operadora" in correcao["texto"]


def test_memoria_sobrevive_a_um_novo_objeto(cliente, memoria):
    memoria.registrar(COBRANCA, "financeiro", origem="Bento Farias", quando=DIA)
    assert len(MemoriaCorrecoes(cliente, EmbeddingLexical()).buscar(PARECIDO)) == 1


def test_nao_usa_correcao_de_assunto_diferente(memoria):
    memoria.registrar(COBRANCA, "financeiro", origem="Bento Farias", quando=DIA)
    assert memoria.buscar(DIFERENTE) == []


def test_corrigir_de_novo_substitui(memoria):
    memoria.registrar(COBRANCA, "rede", origem="Bento Farias", quando=DIA)
    memoria.registrar(COBRANCA, "financeiro", origem="Célia Nakano", quando=DIA + timedelta(days=1))
    assert [c["categoria"] for c in memoria.buscar(PARECIDO)] == ["financeiro"]


def test_se_discordam_a_mais_recente_vem_primeiro(memoria):
    # A antiga é idêntica ao chamado buscado; mesmo assim, a regra nova vale mais.
    memoria.registrar(PARECIDO | {"id": "T-8"}, "rede", origem="Bento Farias", quando=DIA - timedelta(days=200))
    memoria.registrar(COBRANCA, "financeiro", origem="Célia Nakano", quando=DIA)
    assert [c["categoria"] for c in memoria.buscar(PARECIDO)] == ["financeiro", "rede"]


def test_erro_corrigido_nao_se_repete(tmp_path, memoria):
    helpdesk = Helpdesk(tmp_path / "h.db")
    grafo = construir_grafo(InMemorySaver(), ClassificadorDeRegras(), helpdesk, memoria)

    assert processar(grafo, COBRANCA)["decisao"]["categoria"] == "rede"  # o erro
    memoria.registrar(COBRANCA, "financeiro", origem="Bento Farias", quando=DIA)

    assert processar(grafo, PARECIDO)["decisao"]["categoria"] == "financeiro"
    assert processar(grafo, DIFERENTE)["decisao"]["categoria"] == "rede"


def test_exemplos_ficam_no_estado_salvo(tmp_path, memoria):
    """Sem isso, você não consegue explicar depois por que ele decidiu assim."""
    memoria.registrar(COBRANCA, "financeiro", origem="Bento Farias", quando=DIA)
    classificador = ClassificadorFixo()
    grafo = construir_grafo(InMemorySaver(), classificador, Helpdesk(tmp_path / "h.db"), memoria)
    final = processar(grafo, PARECIDO)
    assert [e["chamado_id"] for e in final["exemplos"]] == ["T-1"]
    assert classificador.chamadas[0][1] == final["exemplos"]
