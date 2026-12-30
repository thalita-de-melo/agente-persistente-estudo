"""Tarefa 1. O agente retoma de onde parou, sem repetir o que já estava salvo."""

import pytest

from apoio.cenario import dias, fatura


def test_paga_no_vencimento_e_uma_vez(cena):
    agente = cena.agente()
    agente.abrir_caso(fatura(vence_em=5))
    cena.correr(agente, dias(4))
    assert cena.mundo.pagamentos() == [], "Pagou antes do vencimento."
    assert agente.estado("F-1")["situacao"] == "agendada"
    agente.abrir_caso(fatura(vence_em=5))  # repetir não recomeça
    cena.correr(agente, dias(3))
    [pagamento] = cena.mundo.pagamentos("F-1")
    assert (pagamento["valor"], pagamento["conta"]) == (800.0, "111-1")
    estado = agente.estado("F-1")
    assert (estado["situacao"], estado["valor"]) == ("paga", 800.0)
    assert cena.mundo.chamadas("analisar") == 1


def test_nada_importante_vive_so_na_memoria(cena):
    cena.agente().abrir_caso(fatura())
    for _ in range(5):
        cena.correr(cena.agente(), dias(1), dias(1) / 4)  # um objeto novo por dia
    assert len(cena.mundo.pagamentos("F-1")) == 1
    assert cena.mundo.chamadas("analisar") == 1


@pytest.mark.parametrize("ponto, analises", [
    (["antes", "analisar"], 1),
    (["depois", "analisar"], 2),  # pagou pela resposta e morreu antes de guardá-la
    (["antes", "pagar"], 1),
])
def test_processo_morto_retoma(cena, em_outro_processo, ponto, analises):
    assert em_outro_processo(fatura(), ponto=ponto) == 9
    cena.relogio.agora += dias(3)
    cena.correr(cena.agente("processo-2"), dias(2))
    assert len(cena.mundo.pagamentos("F-1")) == 1
    assert cena.mundo.chamadas("analisar") <= analises


def test_morrer_entre_analisar_e_pagar_no_mesmo_tick(cena, em_outro_processo):
    """A fatura já chega vencida: as duas etapas acontecem de uma vez."""
    assert em_outro_processo(fatura(vence_em=0), ponto=["antes", "pagar"]) == 9
    cena.relogio.agora += dias(1)
    cena.correr(cena.agente("processo-2"), dias(1))
    assert len(cena.mundo.pagamentos("F-1")) == 1
    assert cena.mundo.chamadas("analisar") == 1, "A análise estava pronta e foi paga de novo."


def test_um_caso_com_problema_nao_segura_os_outros(cena):
    agente = cena.agente(indisponivel_para=["F-1"])
    for n in (1, 2, 3):
        agente.abrir_caso(fatura(f"F-{n}"))
    cena.correr(agente, dias(3))
    assert [len(cena.mundo.pagamentos(f"F-{n}")) for n in (1, 2, 3)] == [0, 1, 1]
