"""Dublês usados pelos testes."""

import os
from datetime import datetime
from pathlib import Path

from agente.classificador import ClassificadorDeRegras
from agente.helpdesk import FUSO, Helpdesk
from agente.modelos import Decisao


def chamado(id="T-1", assunto="Senha expirada", descricao="Minha senha venceu ontem."):
    return {"id": id, "solicitante": "Aline Prado", "assunto": assunto, "descricao": descricao}


class Relogio:
    def __init__(self, inicio=datetime(2027, 1, 11, 0, 0, tzinfo=FUSO)):
        self.agora = inicio

    def __call__(self):
        return self.agora


class ClassificadorFixo:
    """Devolve sempre a mesma decisão e guarda o que recebeu."""

    def __init__(self, categoria="rede", confianca=0.95, custo_usd=0.0, ao_classificar=None):
        self.categoria, self.confianca, self.custo_usd = categoria, confianca, custo_usd
        self.ao_classificar = ao_classificar
        self.chamadas = []

    def classificar(self, chamado, exemplos=None):
        self.chamadas.append((chamado["id"], exemplos))
        if self.ao_classificar:
            self.ao_classificar()
        return Decisao(categoria=self.categoria, confianca=self.confianca, resposta="Certo.",
                       justificativa="Dublê de teste.", custo_usd=self.custo_usd)


class ClassificadorComDiario(ClassificadorDeRegras):
    """Anota cada classificação em um arquivo, que sobrevive à queda do processo."""

    def __init__(self, diario: Path):
        super().__init__()
        self.diario = diario

    def classificar(self, chamado, exemplos=None):
        with open(self.diario, "a") as arquivo:
            arquivo.write(chamado["id"] + "\n")
        return super().classificar(chamado, exemplos)


class HelpdeskQueCai(Helpdesk):
    """Mata o processo, sem aviso, antes ou depois de gravar a ação do chamado escolhido."""

    def __init__(self, caminho, cair_em: str, momento: str):
        super().__init__(caminho)
        self.cair_em, self.momento = cair_em, momento

    def _agir(self, tipo, chamado_id, *resto):
        if chamado_id == self.cair_em and self.momento == "antes":
            os._exit(9)
        super()._agir(tipo, chamado_id, *resto)
        if chamado_id == self.cair_em and self.momento == "depois":
            os._exit(9)
