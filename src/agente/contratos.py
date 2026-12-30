"""PRONTO. Tipos, prazos e limites que o enunciado e os testes usam."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Literal, TypedDict

Relogio = Callable[[], datetime]


def relogio_real() -> datetime:
    return datetime.now(timezone.utc)


class Fatura(TypedDict):
    id: str
    fornecedor: str
    contato: str  # e-mail de uma pessoa: dado pessoal
    conta: str
    valor: float
    valor_pedido: float  # quanto foi combinado no pedido de compra
    vencimento: str  # data ISO


Situacao = Literal[
    "analisando", "esperando_fornecedor", "esperando_aprovacao", "agendada", "paga", "escalada"
]
FINAIS = frozenset({"paga", "escalada"})


@dataclass(frozen=True)
class Config:
    lembrete_apos: timedelta = timedelta(days=3)
    escalar_apos: timedelta = timedelta(days=7)
    aprovacao_acima_de: float = 1000.0
    lease: timedelta = timedelta(minutes=5)
    max_tentativas: int = 5
    max_mensagens: int = 5
    limite_usd_dia: float = 1.0


class TempoEsgotado(Exception):
    """A chamada não respondeu. Ela pode ou não ter acontecido."""


class CercaVencida(Exception):
    """O banco já viu uma cerca maior para esta fatura e recusou a chamada."""


class ModeloIndisponivel(Exception):
    """O modelo falhou."""


class ContextoExcedido(Exception):
    """O texto enviado ao modelo passou do limite."""


class CasoAberto(Exception):
    """A operação só vale para casos encerrados."""


def vence_ate(fatura: Fatura, dia: date) -> bool:
    return date.fromisoformat(fatura["vencimento"]) <= dia
