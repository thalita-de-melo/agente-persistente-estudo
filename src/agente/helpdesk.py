"""PRONTO. Sistema de chamados fictício, em SQLite. Para o agente, é um sistema externo.

O que você grava aqui é efeito colateral: não volta atrás quando o processo cai.
Por isso `responder` e `escalar` aceitam uma `chave`. Duas ações com a mesma chave
viram uma só; sem chave, cada chamada cria uma ação nova.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .modelos import Chamado

FUSO = ZoneInfo("America/Sao_Paulo")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS chamados (id TEXT PRIMARY KEY, corpo TEXT NOT NULL, recebido_em TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS acoes (
  n INTEGER PRIMARY KEY AUTOINCREMENT, chamado_id TEXT NOT NULL, tipo TEXT NOT NULL,
  categoria TEXT NOT NULL, texto TEXT NOT NULL, chave TEXT UNIQUE, contexto TEXT NOT NULL, em TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS revisoes (chamado_id TEXT PRIMARY KEY, categoria TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS relatorios (dia TEXT PRIMARY KEY, corpo TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS gastos (chave TEXT PRIMARY KEY, usd REAL NOT NULL, dia TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS parada (unica INTEGER PRIMARY KEY CHECK (unica = 1), motivo TEXT NOT NULL);
"""


def agora_sp() -> datetime:
    return datetime.now(FUSO)


class Helpdesk:
    def __init__(self, caminho: str | Path, relogio: Callable[[], datetime] = agora_sp):
        self.caminho = str(caminho)
        self.relogio = relogio
        Path(self.caminho).parent.mkdir(parents=True, exist_ok=True)
        with self._conectar() as con:
            con.executescript(ESQUEMA)

    def _conectar(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.caminho, timeout=10, isolation_level=None)
        con.row_factory = sqlite3.Row
        return con

    def _executar(self, sql: str, args: tuple = ()) -> list[sqlite3.Row]:
        con = self._conectar()
        try:
            return con.execute(sql, args).fetchall()
        finally:
            con.close()

    # --- fila -----------------------------------------------------------
    def adicionar(self, chamado: Chamado) -> None:
        """Coloca o chamado na fila. Repetir o mesmo id não duplica."""
        self._executar(
            "INSERT OR IGNORE INTO chamados VALUES (?, ?, ?)",
            (chamado["id"], json.dumps(chamado, ensure_ascii=False), self.relogio().isoformat()),
        )

    def pendentes(self) -> list[Chamado]:
        """Chamados que ainda não receberam nenhuma ação, por ordem de chegada."""
        linhas = self._executar(
            "SELECT corpo FROM chamados WHERE id NOT IN (SELECT chamado_id FROM acoes) ORDER BY rowid"
        )
        return [json.loads(linha["corpo"]) for linha in linhas]

    # --- ações (efeitos colaterais) --------------------------------------
    def responder(self, chamado_id: str, categoria: str, texto: str,
                  chave: str | None = None, contexto: dict | None = None) -> None:
        self._agir("resposta", chamado_id, categoria, texto, chave, contexto)

    def escalar(self, chamado_id: str, categoria: str, motivo: str,
                chave: str | None = None, contexto: dict | None = None) -> None:
        self._agir("escalado", chamado_id, categoria, motivo, chave, contexto)

    def _agir(self, tipo, chamado_id, categoria, texto, chave, contexto) -> None:
        self._executar(
            "INSERT OR IGNORE INTO acoes (chamado_id, tipo, categoria, texto, chave, contexto, em)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (chamado_id, tipo, categoria, texto, chave,
             json.dumps(contexto or {}, ensure_ascii=False), self.relogio().isoformat()),
        )

    def acoes(self, chamado_id: str | None = None, dia: date | None = None) -> list[dict]:
        linhas = [dict(linha) for linha in self._executar("SELECT * FROM acoes ORDER BY n")]
        for linha in linhas:
            linha["contexto"] = json.loads(linha["contexto"])
        return [
            linha for linha in linhas
            if (chamado_id is None or linha["chamado_id"] == chamado_id)
            and (dia is None or datetime.fromisoformat(linha["em"]).date() == dia)
        ]

    # --- revisão humana e relatório (tarefa 8) ----------------------------
    def revisar(self, chamado_id: str, categoria_correta: str) -> None:
        self._executar("INSERT OR REPLACE INTO revisoes VALUES (?, ?)", (chamado_id, categoria_correta))

    def revisoes(self) -> dict[str, str]:
        return {r["chamado_id"]: r["categoria"] for r in self._executar("SELECT * FROM revisoes")}

    def salvar_relatorio(self, dia: date, corpo: dict) -> None:
        """Falha se o dia já tiver relatório. O agente deve evitar gerar dois."""
        self._executar("INSERT INTO relatorios VALUES (?, ?)", (dia.isoformat(), json.dumps(corpo)))

    def ler_relatorio(self, dia: date) -> dict | None:
        linhas = self._executar("SELECT corpo FROM relatorios WHERE dia = ?", (dia.isoformat(),))
        return json.loads(linhas[0]["corpo"]) if linhas else None

    # --- gasto e parada (tarefas 12 e 13) ----------------------------------------
    def registrar_gasto(self, chave: str, usd: float) -> None:
        """Repetir a mesma chave não soma duas vezes."""
        self._executar(
            "INSERT OR IGNORE INTO gastos VALUES (?, ?, ?)", (chave, usd, self.relogio().date().isoformat())
        )

    def gasto_do_dia(self, dia: date | None = None) -> float:
        dia = dia or self.relogio().date()
        return self._executar(
            "SELECT COALESCE(SUM(usd), 0) AS total FROM gastos WHERE dia = ?", (dia.isoformat(),)
        )[0]["total"]

    def parar(self, motivo: str) -> None:
        self._executar("INSERT OR REPLACE INTO parada VALUES (1, ?)", (motivo,))

    def religar(self) -> None:
        self._executar("DELETE FROM parada")

    def motivo_da_parada(self) -> str | None:
        linhas = self._executar("SELECT motivo FROM parada")
        return linhas[0]["motivo"] if linhas else None
