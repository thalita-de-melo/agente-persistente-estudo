"""Relógio, faturas e quedas que os testes usam."""

import gc
import threading
from datetime import datetime, timedelta, timezone

from agente.agente import Agente
from agente.contratos import Config
from agente.mundo import Modelo, Mundo

INICIO = datetime(2027, 3, 1, 9, 0, tzinfo=timezone.utc)
MEIA_HORA = timedelta(minutes=30)


def dias(n):
    return timedelta(days=n)


class Queda(BaseException):
    """O processo morreu aqui. É BaseException para um `except Exception` não salvar ninguém.

    Uma queda de verdade não roda `finally` nem fecha conexões; esta roda. As tarefas 1 e 2
    matam processos de verdade.
    """


class Relogio:
    def __init__(self, agora=INICIO):
        self.agora = agora

    def __call__(self):
        return self.agora


def fatura(id="F-1", valor=800.0, valor_pedido=None, vence_em=2, fornecedor="Gráfica Lumen",
           conta="111-1", contato="contato@lumen.example"):
    return {"id": id, "fornecedor": fornecedor, "contato": contato, "conta": conta, "valor": valor,
            "valor_pedido": valor if valor_pedido is None else valor_pedido,
            "vencimento": (INICIO + dias(vence_em)).date().isoformat()}


class Cena:
    """Um mundo, um banco e quantos trabalhadores o teste quiser."""

    def __init__(self, pasta, dsn):
        self.pasta, self.dsn, self.relogio = pasta, dsn, Relogio()
        self.mundo = Mundo(pasta / "mundo.db", self.relogio)

    def agente(self, nome="a", gancho=None, indisponivel_para=(), versao=1, **config):
        mundo = Mundo(self.pasta / "mundo.db", self.relogio, gancho)
        mundo._falhas = self.mundo._falhas  # `cena.mundo.falhar(...)` vale para todos
        return Agente(self.dsn, mundo, Modelo(mundo, frozenset(indisponivel_para)), self.relogio,
                      nome=nome, versao=versao, config=Config(**config))

    def correr(self, agente, quanto, passo=MEIA_HORA):
        """Adianta o relógio de `passo` em `passo`, com um tick em cada parada."""
        ate = self.relogio.agora + quanto
        agente.tick()
        while self.relogio.agora < ate:
            self.relogio.agora += passo
            agente.tick()

    def correr_juntos(self, agentes, quanto, passo=MEIA_HORA):
        """O mesmo, com todos os agentes rodando `tick` ao mesmo tempo."""
        ate, erros = self.relogio.agora + quanto, []

        def rodar(agente):
            try:
                agente.tick()
            except Exception as erro:  # o contrato diz que nada sai do tick
                erros.append(erro)

        while self.relogio.agora < ate:
            linhas = [threading.Thread(target=rodar, args=(a,)) for a in agentes]
            for linha in linhas:
                linha.start()
            for linha in linhas:
                linha.join(60)
                assert not linha.is_alive(), "Um trabalhador ficou travado."
            assert not erros, erros
            self.relogio.agora += passo


def cair_em(momento, operacao, vez=1):
    """Gancho que derruba o agente na `vez`-ésima passagem pelo ponto."""
    vistas = [0]

    def gancho(m, o):
        if (m, o) == (momento, operacao):
            vistas[0] += 1
            if vistas[0] == vez:
                raise Queda(f"{momento} de {operacao}")

    return gancho


def recolher_mortos():
    """Fecha as conexões que os agentes mortos deixaram para trás."""
    gc.collect()
