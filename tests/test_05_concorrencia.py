"""Tarefa 5. Vários trabalhadores no mesmo banco, e um deles acorda atrasado."""

import time
from datetime import timedelta

import pytest

from apoio.cenario import dias, fatura


def test_tres_trabalhadores_dividem_a_fila(cena):
    def lento(momento, operacao):
        time.sleep(0.002)

    agentes = [cena.agente(nome, lento) for nome in "abc"]
    for n in range(12):
        agentes[0].abrir_caso(fatura(f"F-{n}", vence_em=1))
    cena.correr_juntos(agentes, dias(2))
    for n in range(12):
        assert len(cena.mundo.pagamentos(f"F-{n}")) == 1
        assert cena.mundo.chamadas("analisar", f"F-{n}") == 1


@pytest.mark.parametrize("ponto", [("antes", "pagar"), ("depois", "pagar"),
                                   ("antes", "analisar"), ("depois", "analisar")])
def test_trabalhador_que_acorda_atrasado(cena, ponto):
    """A pausa no pior instante. Enquanto isso, B assume e termina. Depois, A continua
    de onde estava, sem saber que o tempo passou."""
    b, parou = cena.agente("b"), []

    def gancho(momento, operacao):
        if (momento, operacao) == ponto and not parou:
            parou.append(True)
            cena.correr(b, dias(3))
            assert b.estado("F-1")["situacao"] == "paga", "B ficou bloqueado esperando A."

    a = cena.agente("a", gancho)
    a.abrir_caso(fatura(vence_em=1))
    cena.correr(a, dias(5))
    assert parou
    assert len(cena.mundo.pagamentos("F-1")) == 1
    assert a.estado("F-1")["situacao"] == "paga", "A gravou por cima do trabalho de B."
    assert cena.mundo.chamadas("analisar") <= 2


def test_caso_de_quem_morreu_volta_para_a_fila(cena):
    from apoio.cenario import Queda, cair_em

    a = cena.agente("a", cair_em("antes", "analisar"))
    a.abrir_caso(fatura(vence_em=1))
    with pytest.raises(Queda):
        a.tick()
    cena.correr(cena.agente("b"), timedelta(hours=1))
    assert cena.mundo.chamadas("analisar") == 1
