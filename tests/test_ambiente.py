"""Confere o ambiente. Deve passar antes de você escrever qualquer código."""

from agente.classificador import ClassificadorDeRegras
from agente.helpdesk import Helpdesk
from agente.modelos import CATEGORIAS, carregar_gabarito, carregar_jsonl
from apoio.dubles import chamado


def test_dados():
    chamados, avaliacao = carregar_jsonl("chamados.jsonl"), carregar_jsonl("avaliacao.jsonl")
    assert (len(chamados), len(avaliacao)) == (50, 20)
    assert {c["id"] for c in chamados} == set(carregar_gabarito())
    assert {c["id"] for c in avaliacao} == set(carregar_gabarito("avaliacao_gabarito.jsonl"))
    assert set(carregar_gabarito().values()) == set(CATEGORIAS)
    assert not {c["descricao"] for c in chamados} & {c["descricao"] for c in avaliacao}


def test_classificador_de_regras_comeca_abaixo_da_meta():
    gabarito = carregar_gabarito()
    acertos = sum(
        ClassificadorDeRegras().classificar(c)["categoria"] == gabarito[c["id"]]
        for c in carregar_jsonl("chamados.jsonl")
    )
    assert acertos == 36  # 72%. A meta é 90%.


def test_helpdesk_usa_a_chave_para_nao_repetir(tmp_path):
    helpdesk = Helpdesk(tmp_path / "h.db")
    helpdesk.adicionar(chamado())
    for _ in range(2):
        helpdesk.responder("T-1", "acesso", "Oi", chave="k")
    assert len(helpdesk.acoes("T-1")) == 1
    helpdesk.responder("T-1", "acesso", "Oi")
    assert len(helpdesk.acoes("T-1")) == 2


def test_postgres_no_ar(postgres_url):
    assert postgres_url
