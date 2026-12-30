"""Tarefa 9. Parar, limitar e desistir, em um agente que não tem fim natural."""

from datetime import datetime

import pytest

from apoio.cenario import dias, fatura


def efeitos(cena):
    return len(cena.mundo.pagamentos()) + len(cena.mundo.enviadas()) + len(cena.mundo.tarefas())


@pytest.mark.parametrize("valor_pedido", [800.0, 700.0])
def test_parar_no_meio_de_uma_chamada_ao_modelo(cena, valor_pedido):
    pessoa = cena.agente("pessoa")

    def gancho(momento, operacao):
        if (momento, operacao) == ("depois", "analisar"):
            pessoa.parar("resposta estranha")

    agente = cena.agente(gancho=gancho)
    agente.abrir_caso(fatura(valor_pedido=valor_pedido, vence_em=0))
    agente.abrir_caso(fatura("F-2", vence_em=0))
    cena.correr(agente, dias(1))
    cena.correr(cena.agente("b"), dias(1))  # vale também para quem chega depois
    assert efeitos(cena) == 0
    assert cena.mundo.chamadas() == 1
    pessoa.religar()
    cena.correr(cena.agente("b"), dias(2))
    assert len(cena.mundo.pagamentos("F-2")) == 1
    assert cena.mundo.chamadas("analisar") == 2, "Perdeu o que o modelo já tinha respondido."


def test_teto_de_gasto_com_tres_trabalhadores(cena):
    agentes = [cena.agente(nome, limite_usd_dia=0.05) for nome in "abc"]
    for n in range(12):
        agentes[0].abrir_caso(fatura(f"F-{n}", vence_em=1))
    primeiro = cena.relogio.agora.date()
    cena.correr_juntos(agentes, dias(4))
    for n in range(5):
        assert cena.mundo.gasto(primeiro + dias(n)) <= 0.05 + 1e-9
    assert len(cena.mundo.pagamentos()) == 12, "Quem ficou sem verba precisa voltar no dia seguinte."


def test_desiste_mesmo_reiniciando_a_cada_tentativa(cena):
    cena.agente().abrir_caso(fatura())
    for _ in range(3 * 24):
        cena.correr(cena.agente(indisponivel_para=["F-1"]), dias(1) / 24, dias(1) / 24 / 6)
    quando = [datetime.fromisoformat(c["em"]) for c in cena.mundo._sql("SELECT em FROM chamadas ORDER BY n")]
    assert 2 <= len(quando) <= 5
    esperas = [b - a for a, b in zip(quando, quando[1:])]
    assert esperas == sorted(esperas) and esperas[-1] > esperas[0], "A espera precisa crescer."
    assert len(cena.mundo.tarefas("F-1", "escalado")) == 1
    assert cena.agente().estado("F-1")["situacao"] == "escalada"


def test_conversa_com_um_robo_tem_fim(cena):
    def resposta_automatica(momento, operacao):
        if (momento, operacao) == ("depois", "enviar"):
            cena.mundo.fornecedor_escreve("F-1", "valor correto: 950.00")

    agente = cena.agente(gancho=resposta_automatica)
    agente.abrir_caso(fatura(valor=950.0, valor_pedido=800.0))
    cena.correr(agente, dias(15))
    assert 2 <= len(cena.mundo.enviadas("F-1")) <= 5
    assert agente.estado("F-1")["situacao"] == "escalada"
    assert cena.mundo.pagamentos() == []
