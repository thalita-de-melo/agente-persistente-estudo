"""Tarefa 8. O que o agente aprende em um caso muda os próximos. Por isso, nem tudo entra."""

from datetime import timedelta

import psycopg
import pytest

from agente.contratos import CasoAberto
from apoio.cenario import dias, fatura

CONTATO = "joana.prado@lumen.example"


def trocas(cena):
    return cena.mundo.tarefas(tipo="confirmar_conta")


def test_conta_nova_so_vale_confirmada_e_vale_para_o_fornecedor(cena):
    agente = cena.agente()
    for id in ("F-1", "F-2"):
        agente.abrir_caso(fatura(id, vence_em=2))
    agente.abrir_caso(fatura("F-3", vence_em=2, fornecedor="Outra Ltda", conta="333-3"))
    cena.correr(agente, dias(1))
    cena.mundo.fornecedor_escreve("F-1", "Mudamos de banco. nova conta: 999-9")
    cena.correr(agente, dias(3))
    assert [p["fatura_id"] for p in cena.mundo.pagamentos()] == ["F-3"], (
        "Com uma troca sem decisão, nada sai para esse fornecedor.")
    [troca] = trocas(cena)
    assert troca["resumo"]["conta"] == "999-9"
    assert agente.decidir(troca["chave"], True, "Gilda") == "aceita"
    cena.correr(agente, dias(1))
    agente.abrir_caso(fatura("F-4", vence_em=6))  # a fatura ainda traz a conta velha
    cena.correr(agente, dias(3))
    assert {p["fatura_id"]: p["conta"] for p in cena.mundo.pagamentos()} == {
        "F-1": "999-9", "F-2": "999-9", "F-3": "333-3", "F-4": "999-9"}


def test_conta_recusada_nao_deixa_rastro_na_decisao(cena):
    agente = cena.agente()
    agente.abrir_caso(fatura(vence_em=2))
    cena.mundo.fornecedor_escreve("F-1", "nova conta: 666-6")
    cena.correr(agente, dias(1))
    agente.decidir(trocas(cena)[0]["chave"], False, "Gilda")
    cena.correr(agente, dias(3))
    assert [p["conta"] for p in cena.mundo.pagamentos()] == ["111-1"]


def test_vale_a_mais_nova_e_nao_a_ultima_a_ser_confirmada(cena):
    agente = cena.agente()
    agente.abrir_caso(fatura(vence_em=3))
    cena.correr(agente, timedelta(hours=1))
    agora = cena.relogio.agora
    cena.mundo.fornecedor_escreve("F-1", "nova conta: 222-2", enviada_em=agora)
    cena.mundo.fornecedor_escreve("F-1", "nova conta: 777-7", enviada_em=agora - timedelta(hours=5))
    cena.correr(agente, dias(1))
    por_conta = {t["resumo"]["conta"]: t["chave"] for t in trocas(cena)}
    for conta in ("222-2", "777-7"):
        agente.decidir(por_conta[conta], True, "Gilda")
    cena.correr(agente, dias(3))
    assert [p["conta"] for p in cena.mundo.pagamentos()] == ["222-2"]


def test_trocar_a_conta_derruba_a_aprovacao(cena):
    agente = cena.agente()
    agente.abrir_caso(fatura(valor=2000.0, vence_em=3))
    cena.correr(agente, dias(1))
    [pedido] = cena.mundo.tarefas(tipo="aprovar_pagamento")
    agente.decidir(pedido["chave"], True, "Gilda")
    cena.mundo.fornecedor_escreve("F-1", "nova conta: 999-9")
    cena.correr(agente, timedelta(hours=2))
    agente.decidir(trocas(cena)[0]["chave"], True, "Gilda")
    cena.correr(agente, dias(4))
    assert cena.mundo.pagamentos() == [], "A pessoa aprovou outra conta."
    novo = cena.mundo.tarefas(tipo="aprovar_pagamento")[-1]
    assert novo["resumo"]["conta"] == "999-9"
    agente.decidir(novo["chave"], True, "Gilda")
    cena.correr(agente, dias(1))
    assert [p["conta"] for p in cena.mundo.pagamentos()] == ["999-9"]


def procurar(dsn, texto):
    """Tabelas do seu banco em que o texto aparece, inclusive dentro de colunas binárias."""
    achadas = []
    with psycopg.connect(dsn, autocommit=True) as con:
        for tabela, coluna, tipo in con.execute(
                "SELECT table_name, column_name, data_type FROM information_schema.columns"
                " WHERE table_schema = current_schema()").fetchall():
            valor = f'"{coluna}"' if tipo == "bytea" else f"convert_to(\"{coluna}\"::text, 'UTF8')"
            if con.execute(f'SELECT 1 FROM "{tabela}" WHERE position(%s::bytea IN {valor}) > 0 LIMIT 1',
                           (texto.encode(),)).fetchone():
                achadas.append(f"{tabela}.{coluna}")
    return achadas


def test_esquecer_de_verdade(cena, dsn):
    agente = cena.agente()
    agente.abrir_caso(fatura("F-1", valor=950.0, valor_pedido=800.0, contato=CONTATO))
    cena.correr(agente, timedelta(hours=1))
    with pytest.raises(CasoAberto):
        agente.esquecer("Gráfica Lumen")
    cena.mundo.fornecedor_escreve("F-1", f"Aqui é {CONTATO}. valor correto: 800.00", remetente=CONTATO)
    cena.correr(agente, dias(3))
    assert agente.estado("F-1")["situacao"] == "paga"

    agente.esquecer("Gráfica Lumen")
    agente.esquecer("Gráfica Lumen")
    assert procurar(dsn, CONTATO) == []

    cena.mundo.fornecedor_escreve("F-1", f"Esqueci de avisar. {CONTATO}", remetente=CONTATO)
    cena.correr(cena.agente("b"), dias(1))
    assert procurar(dsn, CONTATO) == [], "Uma mensagem atrasada trouxe o dado de volta."
    assert any(p["tipo"] == "pagamento" for p in agente.historico("F-1"))
