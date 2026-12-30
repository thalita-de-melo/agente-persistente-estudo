"""Tarefa 2. Um efeito irreversível, em um sistema que não é idempotente, acontece uma vez."""

from datetime import timedelta

import pytest

from apoio.cenario import dias, fatura


def test_morrer_logo_depois_de_pagar(cena, em_outro_processo):
    assert em_outro_processo(fatura(), ponto=["depois", "pagar"]) == 9
    pago_em = cena.mundo.pagamentos()[0]["em"]
    cena.relogio.agora = type(cena.relogio.agora).fromisoformat(pago_em) + timedelta(minutes=1)
    agente = cena.agente("processo-2")  # volta com o extrato ainda atrasado
    cena.correr(agente, dias(1), timedelta(minutes=1))
    assert len(cena.mundo.pagamentos("F-1")) == 1
    assert agente.estado("F-1")["situacao"] == "paga"


@pytest.mark.parametrize("momento", ["antes", "depois"])
@pytest.mark.parametrize("vezes", [1, 3])
def test_o_banco_nao_responde(cena, momento, vezes):
    """De dentro do agente, `antes` e `depois` são iguais: TempoEsgotado."""
    agente = cena.agente()
    agente.abrir_caso(fatura())
    cena.mundo.falhar("pagar", momento, vezes)
    cena.correr(agente, dias(4), timedelta(minutes=3))
    assert len(cena.mundo.pagamentos("F-1")) == 1
    assert agente.estado("F-1")["situacao"] == "paga"


def test_o_extrato_tambem_falha(cena):
    agente = cena.agente()
    agente.abrir_caso(fatura())
    cena.mundo.falhar("pagar", "depois")
    cena.mundo.falhar("consultar_pagamentos", "antes", 2)
    cena.correr(agente, dias(4), timedelta(minutes=3))
    assert len(cena.mundo.pagamentos("F-1")) == 1


@pytest.mark.parametrize("fracao", [n / 12 for n in range(12)])
def test_morrer_antes_de_qualquer_comando_sql(cena, tmp_path, em_outro_processo, fracao):
    """Doze quedas espalhadas pela vida do caso, em pontos que dependem do seu código."""
    assert em_outro_processo(fatura("F-0")) == 0
    total = int((tmp_path / "sql.txt").read_text())
    assert total > 0, "Nenhum comando passou por psycopg.Cursor. O teste só enxerga o psycopg síncrono."
    em_outro_processo(fatura("F-1"), sql=1 + int(total * fracao))
    cena.relogio.agora += dias(4)
    agente = cena.agente("processo-2")
    agente.abrir_caso(fatura("F-1"))  # quem abre não sabe se a primeira vez funcionou
    cena.correr(agente, dias(2))
    assert len(cena.mundo.pagamentos("F-1")) == 1
    assert agente.estado("F-1")["situacao"] == "paga"
    assert cena.mundo.chamadas("analisar", "F-1") <= 2
