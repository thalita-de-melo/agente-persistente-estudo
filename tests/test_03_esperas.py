"""Tarefa 3. O caso passa dias parado, e o mundo continua andando."""

from datetime import timedelta

import pytest

from agente.mundo import VALIDADE_CHAVE
from apoio.cenario import Queda, cair_em, dias, fatura

CARA = dict(valor=950.0, valor_pedido=800.0, vence_em=2)


def tipos(cena, id="F-1"):
    return [m["tipo"] for m in cena.mundo.enviadas(id)]


def test_lembra_uma_vez_e_depois_escala(cena):
    cena.agente().abrir_caso(fatura(**CARA))
    for _ in range(10):  # um reinício por dia
        cena.correr(cena.agente(), dias(1), timedelta(hours=2))
    assert tipos(cena) == ["pedido_correcao", "lembrete"]
    assert len(cena.mundo.tarefas("F-1", "escalado")) == 1
    assert cena.agente().estado("F-1")["situacao"] == "escalada"
    assert cena.mundo.pagamentos() == []


@pytest.mark.parametrize("volta_no_dia, esperado, escaladas", [
    (6, ["pedido_correcao", "lembrete"], 0),
    (9, ["pedido_correcao"], 1),  # um lembrete seguido de escalada não ajuda ninguém
])
def test_desligado_durante_os_prazos(cena, volta_no_dia, esperado, escaladas):
    agente = cena.agente()
    agente.abrir_caso(fatura(**CARA))
    cena.correr(agente, dias(1))
    cena.relogio.agora += dias(volta_no_dia - 1)
    cena.correr(cena.agente(), timedelta(hours=3))
    assert tipos(cena) == esperado
    assert len(cena.mundo.tarefas("F-1", "escalado")) == escaladas


def test_resposta_repetida_e_fora_de_ordem(cena):
    agente = cena.agente()
    agente.abrir_caso(fatura(**CARA))
    cena.correr(agente, timedelta(hours=1))
    ontem, hoje = cena.relogio.agora, cena.relogio.agora + dias(1)
    cena.relogio.agora = hoje
    cena.mundo.fornecedor_escreve("F-1", "valor correto: 780.00", mensagem_id="m-2", copias=3)
    agente.tick()
    cena.mundo.fornecedor_escreve("F-1", "valor correto: 799.00", mensagem_id="m-1", enviada_em=ontem)
    cena.mundo.fornecedor_escreve("F-1", "valor correto: 780.00", mensagem_id="m-2", enviada_em=hoje)
    cena.correr(agente, dias(3))
    assert [p["valor"] for p in cena.mundo.pagamentos("F-1")] == [780.0]
    assert cena.mundo.chamadas("interpretar") <= 2, "Pagou para ler a mesma mensagem mais de uma vez."
    assert cena.mundo._operar("receber", lambda con: con.execute(
        "SELECT * FROM entregas WHERE confirmada = 0").fetchall()) == []


@pytest.mark.parametrize("momento", ["antes", "depois"])
def test_cair_ao_confirmar_a_entrega(cena, momento):
    agente = cena.agente()
    agente.abrir_caso(fatura(**CARA))
    cena.correr(agente, timedelta(hours=1))
    cena.mundo.fornecedor_escreve("F-1", "valor correto: 800.00")
    with pytest.raises(Queda):
        cena.agente(gancho=cair_em(momento, "confirmar")).tick()
    cena.correr(cena.agente(), dias(3))
    assert [p["valor"] for p in cena.mundo.pagamentos("F-1")] == [800.0]
    assert "lembrete" not in tipos(cena)


def test_cair_depois_de_enviar(cena):
    agente = cena.agente(gancho=cair_em("depois", "enviar"))
    agente.abrir_caso(fatura(**CARA))
    with pytest.raises(Queda):
        cena.correr(agente, dias(1))
    cena.correr(cena.agente(), VALIDADE_CHAVE - timedelta(hours=1))
    assert tipos(cena) == ["pedido_correcao"]


def test_resposta_chega_antes_de_o_agente_comecar_a_esperar(cena):
    respondeu = []

    def gancho(momento, operacao):
        if (momento, operacao) == ("depois", "enviar") and not respondeu:
            respondeu.append(cena.mundo.fornecedor_escreve("F-1", "valor correto: 800.00"))

    agente = cena.agente(gancho=gancho)
    agente.abrir_caso(fatura(**CARA))
    cena.correr(agente, dias(2))
    assert [p["valor"] for p in cena.mundo.pagamentos("F-1")] == [800.0]
    assert tipos(cena) == ["pedido_correcao"]


def test_mensagem_de_caso_encerrado_ou_desconhecido_nao_trava_o_correio(cena):
    agente = cena.agente()
    agente.abrir_caso(fatura())
    cena.correr(agente, dias(3))
    for id in ("F-1", "F-999"):
        cena.mundo.fornecedor_escreve(id, "valor correto: 1.00")
    cena.correr(agente, dias(1))
    assert cena.mundo.receber() == []
    assert len(cena.mundo.pagamentos("F-1")) == 1
