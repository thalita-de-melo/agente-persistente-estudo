"""Tarefas 2 a 4. Pronto quando: você derruba o processo no meio e ele retoma do ponto salvo."""

import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from agente.grafo import construir_grafo, processar
from agente.helpdesk import Helpdesk
from agente.modelos import carregar_jsonl
from apoio.dubles import ClassificadorFixo, chamado

TESTES = Path(__file__).parent


@pytest.mark.parametrize("confianca, tipo", [(0.95, "resposta"), (0.7, "resposta"), (0.69, "escalado")])
def test_responde_com_certeza_e_escala_com_duvida(tmp_path, confianca, tipo):
    helpdesk = Helpdesk(tmp_path / "h.db")
    grafo = construir_grafo(InMemorySaver(), ClassificadorFixo(confianca=confianca), helpdesk)
    final = processar(grafo, chamado())
    assert final["decisao"]["categoria"] == "rede"
    assert [a["tipo"] for a in helpdesk.acoes("T-1")] == [tipo]


def test_chamado_concluido_nao_e_refeito(tmp_path):
    helpdesk, classificador = Helpdesk(tmp_path / "h.db"), ClassificadorFixo()
    grafo = construir_grafo(InMemorySaver(), classificador, helpdesk)
    primeiro = processar(grafo, chamado())
    segundo = processar(grafo, chamado())
    assert segundo["decisao"] == primeiro["decisao"]
    assert len(classificador.chamadas) == 1
    assert len(helpdesk.acoes("T-1")) == 1


def trabalhar(pasta, url, *queda):
    ambiente = os.environ | {"PYTHONPATH": os.pathsep.join([str(TESTES.parent / "src"), str(TESTES)])}
    return subprocess.run(
        [sys.executable, "-m", "apoio.trabalhador", str(pasta), url, *queda],
        env=ambiente, cwd=TESTES, capture_output=True, text=True, timeout=120,
    )


@pytest.mark.parametrize("momento", ["antes", "depois"])
def test_derruba_no_meio_da_fila_e_retoma(tmp_path, postgres_url, momento):
    """`antes`: o checkpoint da classificação precisa já estar salvo.
    `depois`: a ação já aconteceu, mas o agente não sabe. Ele vai repetir o nó."""
    helpdesk = Helpdesk(tmp_path / "helpdesk.db")
    chamados = carregar_jsonl("chamados.jsonl")
    for c in chamados:
        helpdesk.adicionar(c)
    vitima = chamados[24]["id"]

    queda = trabalhar(tmp_path, postgres_url, vitima, momento)
    assert queda.returncode == 9, f"O processo deveria ter caído em {vitima}.\n{queda.stderr[-2000:]}"

    volta = trabalhar(tmp_path, postgres_url)
    assert volta.returncode == 0, volta.stderr[-2000:]

    ids = {c["id"] for c in chamados}
    acoes = Counter(a["chamado_id"] for a in helpdesk.acoes())
    assert set(acoes) == ids, "Algum chamado ficou sem ação."
    assert set(acoes.values()) == {1}, f"Ação repetida: {[i for i, n in acoes.items() if n > 1]}"

    classificacoes = Counter((tmp_path / "diario.txt").read_text().split())
    assert set(classificacoes) == ids
    repetidos = [i for i, n in classificacoes.items() if n > 1]
    assert not repetidos, f"Classificou de novo em vez de retomar do ponto salvo: {repetidos}"
