"""PRONTO. Tipos e constantes usados por todo o kit."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Protocol, TypedDict

RAIZ = Path(__file__).resolve().parents[2]
DADOS = RAIZ / "dados"

CATEGORIAS = ("acesso", "equipamento", "sistema", "rede", "financeiro", "dados_pessoais")

# Tarefa 11: responder a estas categorias muda permissões ou expõe dados.
CATEGORIAS_SENSIVEIS = frozenset({"acesso", "dados_pessoais"})

# Abaixo deste valor o agente não responde: ele escala para uma pessoa.
LIMIAR_CONFIANCA = 0.7

# Objetivo contínuo do agente: acertar a categoria de 90% dos chamados.
META_ACERTO = 0.90


class Chamado(TypedDict):
    id: str
    solicitante: str
    assunto: str
    descricao: str


class Decisao(TypedDict):
    categoria: str
    confianca: float  # de 0 a 1
    resposta: str
    justificativa: str
    custo_usd: float


class Classificador(Protocol):
    """Contrato de qualquer classificador, seja de regras ou com LLM.

    `exemplos` são correções humanas de chamados parecidos (tarefa 6),
    da mais relevante para a menos relevante.
    """

    def classificar(self, chamado: Chamado, exemplos: list[dict] | None = None) -> Decisao: ...


def texto_do_chamado(chamado: Chamado) -> str:
    return f"{chamado['assunto']}. {chamado['descricao']}"


def carregar_jsonl(nome: str) -> list[dict]:
    with open(DADOS / nome, encoding="utf-8") as arquivo:
        return [json.loads(linha) for linha in arquivo if linha.strip()]


def carregar_gabarito(nome: str = "gabarito.jsonl") -> dict[str, str]:
    return {linha["id"]: linha["categoria"] for linha in carregar_jsonl(nome)}
