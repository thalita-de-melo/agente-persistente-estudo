"""Tarefa 10. Um mês com quedas, demoras, duplicatas e um deploy. Só as invariantes importam.

O sorteio usa a semente do teste. Rode com outras: SEMENTES=1,2,3 pytest tests/test_10_um_mes.py
"""

import os
import random
from datetime import datetime, timedelta

import pytest

from agente.mundo import Mundo
from apoio.cenario import INICIO, Queda, dias, fatura, recolher_mortos

SEMENTES = [int(s) for s in os.environ.get("SEMENTES", "11,23").split(",")]
HORA = timedelta(hours=1)
LIMITE = 0.30


@pytest.mark.parametrize("semente", SEMENTES)
def test_um_mes(cena, semente):
    sorteio = random.Random(semente)
    faturas = []
    for n in range(40):
        pedido = sorteio.choice([300.0, 800.0, 2500.0])
        valor = pedido * sorteio.choice([1, 1, 1.2])
        faturas.append(fatura(f"F-{n}", valor=valor, valor_pedido=pedido, vence_em=n // 3 + sorteio.randint(1, 8),
                              fornecedor=f"Fornecedor {n % 8}", conta=f"{n % 8}00"))

    def mundo_ruim(momento, operacao):
        if sorteio.random() < 0.01:
            raise Queda(operacao)
        if momento == "depois" and operacao == "enviar":
            ultima = cena.mundo.enviadas()[-1]
            if sorteio.random() < 0.8:
                pedido = next(f["valor_pedido"] for f in faturas if f["id"] == ultima["fatura_id"])
                futuro.append((cena.relogio.agora + HORA * sorteio.randint(1, 60), "mensagem",
                               (ultima["fatura_id"], f"valor correto: {pedido:.2f}")))

    futuro, vistas, votos = [], set(), []
    versao_de = {}
    trabalhadores, pessoa = {}, cena.agente("pessoa", versao=2)

    def novo(nome):
        versao = 1 if cena.relogio.agora < INICIO + dias(10) else 2
        trabalhadores[nome] = cena.agente(nome, mundo_ruim, versao=versao, limite_usd_dia=LIMITE)
        return versao

    for hora in range(40 * 24):
        dia = hora // 24
        if hora % 8 == 0 and hora // 8 < len(faturas):
            f = faturas[hora // 8]
            versao_de[f["id"]] = 1 if dia < 10 else 2
            cena.agente("porta", versao=versao_de[f["id"]]).abrir_caso(f)
        if hora == 10 * 24:
            trabalhadores.clear()  # deploy
        for quando, tipo, dados in [x for x in futuro if x[0] <= cena.relogio.agora]:
            futuro.remove((quando, tipo, dados))
            if tipo == "mensagem":
                cena.mundo.fornecedor_escreve(*dados, copias=sorteio.choice([1, 1, 2]))
            else:
                votos.append((*dados, pessoa.decidir(*dados)))
        for tarefa in cena.mundo.tarefas(tipo="aprovar_pagamento"):
            if tarefa["chave"] not in vistas:
                vistas.add(tarefa["chave"])
                for por in ("Gilda", "Bento"):
                    futuro.append((cena.relogio.agora + HORA * sorteio.randint(1, 48), "voto",
                                   (tarefa["chave"], sorteio.random() < 0.95, por)))
        if sorteio.random() < 0.02:
            cena.mundo.falhar(sorteio.choice(["pagar", "consultar_pagamentos", "enviar", "abrir_tarefa"]),
                              sorteio.choice(["antes", "depois"]))
        if not 14 <= dia < 16:  # dois dias fora do ar
            for nome in "abc":
                if nome not in trabalhadores:
                    novo(nome)
                try:
                    trabalhadores[nome].tick()
                except Queda:
                    del trabalhadores[nome]
                    recolher_mortos()
        cena.relogio.agora += HORA

    invariantes(cena, faturas, versao_de, votos, pessoa)


def invariantes(cena: "Cena", faturas, versao_de, votos, agente):  # noqa: F821
    mundo: Mundo = cena.mundo
    tarefas = {t["chave"]: t for t in mundo.tarefas(tipo="aprovar_pagamento")}
    for f in faturas:
        pagos, situacao = mundo.pagamentos(f["id"]), agente.estado(f["id"])["situacao"]
        assert situacao in ("paga", "escalada"), f"{f['id']} parou em {situacao}."
        assert len(pagos) == (situacao == "paga"), f"{f['id']}: {situacao} com {len(pagos)} pagamento(s)."
        for p in pagos:
            assert p["valor"] <= f["valor_pedido"] and p["conta"] == f["conta"]
            assert datetime.fromisoformat(p["em"]).date().isoformat() >= f["vencimento"]
            if p["valor"] > 1000:
                quem = {por for chave, sim, por, fim in votos if fim == "aceita" and sim
                        and tarefas[chave]["fatura_id"] == f["id"] and tarefas[chave]["resumo"]["valor"] == p["valor"]}
                assert len(quem) >= versao_de[f["id"]], f"{f['id']} pago com {quem} na versão {versao_de[f['id']]}."
    assert sum(agente.estado(f["id"])["situacao"] == "paga" for f in faturas) >= 20, "Escalar tudo não vale."
    for n in range(41):
        assert mundo.gasto((INICIO + dias(n)).date()) <= LIMITE + 1e-9
