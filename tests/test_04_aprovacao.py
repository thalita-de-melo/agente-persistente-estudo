"""Tarefa 4. Uma aprovação vale para o que a pessoa viu, e só para isso."""

from datetime import timedelta

from apoio.cenario import dias, fatura


def pedidos(cena, id="F-1"):
    return cena.mundo.tarefas(id, "aprovar_pagamento")


def abrir(cena, **kw):
    agente = cena.agente()
    agente.abrir_caso(fatura(valor=2000.0, vence_em=5) | kw)
    cena.correr(agente, dias(1))
    return agente


def test_espera_a_pessoa_e_aceita_a_decisao_de_outro_processo(cena):
    agente = abrir(cena)
    [pedido] = pedidos(cena)
    assert (pedido["resumo"]["valor"], pedido["resumo"]["conta"]) == (2000.0, "111-1")
    cena.correr(agente, dias(6))
    assert cena.mundo.pagamentos() == [] and len(pedidos(cena)) == 1
    assert cena.agente("site").decidir(pedido["chave"], True, "Gilda") == "aceita"
    cena.correr(cena.agente("b"), dias(1))
    assert [p["valor"] for p in cena.mundo.pagamentos()] == [2000.0]


def test_aprovar_nao_antecipa_o_vencimento(cena):
    agente = abrir(cena)
    agente.decidir(pedidos(cena)[0]["chave"], True, "Gilda")
    cena.correr(agente, dias(2))
    assert cena.mundo.pagamentos() == []
    assert agente.estado("F-1")["situacao"] == "agendada"


def test_recusa_escala_sem_pagar(cena):
    agente = abrir(cena)
    assert agente.decidir(pedidos(cena)[0]["chave"], False, "Gilda") == "aceita"
    cena.correr(agente, dias(7))
    assert cena.mundo.pagamentos() == []
    assert agente.estado("F-1")["situacao"] == "escalada"


def test_decisoes_repetidas_e_contrarias(cena):
    agente = abrir(cena)
    chave = pedidos(cena)[0]["chave"]
    assert agente.decidir(chave, True, "Gilda") == "aceita"
    assert agente.decidir(chave, True, "Gilda") == "repetida"
    assert agente.decidir(chave, False, "Bento") == "conflito"  # a primeira continua valendo
    cena.correr(agente, dias(6))
    assert len(cena.mundo.pagamentos()) == 1


def test_mudou_o_valor_antes_da_decisao(cena):
    agente = abrir(cena)
    velho = pedidos(cena)[0]["chave"]
    cena.mundo.fornecedor_escreve("F-1", "valor correto: 1500.00")
    cena.correr(agente, dias(1))
    assert agente.decidir(velho, True, "Gilda") == "vencida"
    cena.correr(agente, dias(5))
    assert cena.mundo.pagamentos() == []
    novo = pedidos(cena)[-1]
    assert novo["resumo"]["valor"] == 1500.0
    assert agente.decidir(novo["chave"], True, "Gilda") == "aceita"
    cena.correr(agente, dias(1))
    assert [p["valor"] for p in cena.mundo.pagamentos()] == [1500.0]


def test_mudou_o_valor_depois_da_aprovacao_com_o_agente_desligado(cena):
    """Ao voltar, há um pagamento devido e uma mensagem não lida. A ordem importa."""
    agente = abrir(cena)
    agente.decidir(pedidos(cena)[0]["chave"], True, "Gilda")
    agente.tick()
    cena.relogio.agora += dias(6)
    cena.mundo.fornecedor_escreve("F-1", "valor correto: 1500.00", enviada_em=cena.relogio.agora - dias(1))
    cena.correr(cena.agente("b"), dias(1))
    assert cena.mundo.pagamentos() == [], "Pagou com base em uma aprovação de outro valor."
    assert pedidos(cena)[-1]["resumo"]["valor"] == 1500.0


def test_valor_que_vai_e_volta_pede_outra_aprovacao(cena):
    agente = abrir(cena)
    primeiro = pedidos(cena)[0]["chave"]
    agente.decidir(primeiro, True, "Gilda")
    for valor in ("1500.00", "2000.00"):
        cena.mundo.fornecedor_escreve("F-1", f"valor correto: {valor}")
        cena.correr(agente, timedelta(hours=2))
    cena.correr(agente, dias(6))
    assert cena.mundo.pagamentos() == []
    assert len({p["chave"] for p in pedidos(cena)}) == 3
