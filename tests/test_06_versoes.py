"""Tarefa 6. O código muda enquanto há casos no meio do caminho."""

from apoio.cenario import dias, fatura


def chave(cena, id):
    return cena.mundo.tarefas(id, "aprovar_pagamento")[-1]["chave"]


def test_caso_antigo_termina_com_a_regra_antiga(cena):
    v1 = cena.agente("v1", versao=1)
    v1.abrir_caso(fatura("F-1", valor=2000.0))
    cena.correr(v1, dias(1))
    v2 = cena.agente("v2", versao=2)
    v2.abrir_caso(fatura("F-2", valor=2000.0))
    cena.correr(v2, dias(1))
    for id in ("F-1", "F-2"):
        assert v2.decidir(chave(cena, id), True, "Gilda") == "aceita"
    cena.correr(v2, dias(3))
    assert len(cena.mundo.pagamentos("F-1")) == 1
    assert cena.mundo.pagamentos("F-2") == [], "Na versão 2, são duas pessoas."


def test_versao_2_exige_duas_pessoas_diferentes(cena):
    v2 = cena.agente(versao=2)
    v2.abrir_caso(fatura(valor=2000.0))
    cena.correr(v2, dias(1))
    assert v2.decidir(chave(cena, "F-1"), True, "Gilda") == "aceita"
    assert v2.decidir(chave(cena, "F-1"), True, "Gilda") == "repetida"
    cena.correr(v2, dias(3))
    assert cena.mundo.pagamentos() == []
    assert v2.decidir(chave(cena, "F-1"), True, "Bento") == "aceita"
    cena.correr(v2, dias(1))
    assert len(cena.mundo.pagamentos()) == 1


def test_uma_recusa_basta_na_versao_2(cena):
    v2 = cena.agente(versao=2)
    v2.abrir_caso(fatura(valor=2000.0))
    cena.correr(v2, dias(1))
    v2.decidir(chave(cena, "F-1"), True, "Gilda")
    assert v2.decidir(chave(cena, "F-1"), False, "Bento") == "aceita"
    cena.correr(v2, dias(3))
    assert cena.mundo.pagamentos() == []
    assert v2.estado("F-1")["situacao"] == "escalada"


def test_trabalhador_antigo_nao_toca_em_caso_novo(cena):
    """O deploy voltou atrás e só sobrou a versão 1 no ar."""
    v1, v2 = cena.agente("v1", versao=1), cena.agente("v2", versao=2)
    v2.abrir_caso(fatura("F-2"))
    v1.abrir_caso(fatura("F-1"))
    cena.correr(v1, dias(4))
    assert len(cena.mundo.pagamentos("F-1")) == 1
    assert cena.mundo.pagamentos("F-2") == []
    cena.correr(v2, dias(1))
    assert len(cena.mundo.pagamentos("F-2")) == 1
