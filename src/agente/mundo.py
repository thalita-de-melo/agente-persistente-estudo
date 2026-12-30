"""PRONTO. O mundo fora do agente: banco, correio, pessoas e modelo.

Tudo aqui é fictício e fica em um SQLite separado do banco do agente. Não existe
transação que cubra os dois. O mundo é pouco confiável de propósito, e cada
docstring diz o que ele garante e o que não garante.
"""

from __future__ import annotations

import json
import random
import re
import sqlite3
import uuid
from collections.abc import Callable
from datetime import date, datetime, timedelta
from pathlib import Path

from .contratos import (
    CercaVencida,
    ContextoExcedido,
    Fatura,
    ModeloIndisponivel,
    Relogio,
    TempoEsgotado,
)

ATRASO_EXTRATO = timedelta(minutes=10)
VALIDADE_CHAVE = timedelta(hours=24)
LIMITE_CONTEXTO = 4000  # caracteres por chamada ao modelo
CUSTO_USD = 0.01  # por chamada ao modelo, mesmo que a resposta se perca

ESQUEMA = """
PRAGMA journal_mode = WAL;
CREATE TABLE IF NOT EXISTS pagamentos (
  comprovante TEXT PRIMARY KEY, fatura_id TEXT, conta TEXT, valor REAL, em TEXT);
CREATE TABLE IF NOT EXISTS cercas (fatura_id TEXT PRIMARY KEY, maior INTEGER);
CREATE TABLE IF NOT EXISTS enviadas (
  n INTEGER PRIMARY KEY, fatura_id TEXT, tipo TEXT, texto TEXT, chave TEXT, em TEXT);
CREATE TABLE IF NOT EXISTS entregas (
  entrega_id INTEGER PRIMARY KEY, mensagem_id TEXT, fatura_id TEXT, remetente TEXT,
  texto TEXT, enviada_em TEXT, confirmada INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS tarefas (
  chave TEXT PRIMARY KEY, fatura_id TEXT, tipo TEXT, resumo TEXT, em TEXT);
CREATE TABLE IF NOT EXISTS chamadas (n INTEGER PRIMARY KEY, metodo TEXT, sobre TEXT, usd REAL, em TEXT);
"""


class Mundo:
    """`gancho(momento, operacao)` roda antes e depois de cada operação externa.

    Os testes usam o gancho para derrubar o processo, adiantar o relógio ou deixar
    outro trabalhador agir no pior instante possível.
    """

    def __init__(self, caminho: str | Path, relogio: Relogio,
                 gancho: Callable[[str, str], None] | None = None):
        self.caminho, self.relogio = str(caminho), relogio
        self.gancho = gancho or (lambda momento, operacao: None)
        self._falhas: dict[tuple[str, str], int] = {}
        con = self._abrir()
        con.executescript(ESQUEMA)
        con.close()

    # --- banco -----------------------------------------------------------
    def pagar(self, fatura_id: str, conta: str, valor: float, cerca: int | None = None) -> str:
        """Transfere o dinheiro e devolve o comprovante. Não tem volta.

        NÃO é idempotente: duas chamadas são dois pagamentos. Pode lançar
        TempoEsgotado antes ou depois de transferir. Com `cerca`, recusa números
        menores que o maior já visto para a fatura (CercaVencida).
        """
        comprovante = uuid.uuid4().hex

        def fazer(con):
            self._conferir_cerca(con, fatura_id, cerca)
            con.execute("INSERT INTO pagamentos VALUES (?, ?, ?, ?, ?)",
                        (comprovante, fatura_id, conta, valor, self._agora()))

        self._operar("pagar", fazer)
        return comprovante

    def consultar_pagamentos(self, fatura_id: str, cerca: int | None = None) -> list[dict]:
        """O extrato da fatura: `comprovante`, `conta`, `valor` e `em`.

        Um pagamento só aparece ATRASO_EXTRATO depois de feito. Lista vazia quer
        dizer "não vi", e não "não aconteceu". Com `cerca`, registra o número: a
        partir daí o banco recusa quem chegar com um menor.
        """
        limite = (self.relogio() - ATRASO_EXTRATO).isoformat()

        def fazer(con):
            self._conferir_cerca(con, fatura_id, cerca)
            return con.execute("SELECT * FROM pagamentos WHERE fatura_id = ? AND em <= ? ORDER BY em",
                               (fatura_id, limite)).fetchall()

        return [dict(linha) for linha in self._operar("consultar_pagamentos", fazer)]

    # --- correio ---------------------------------------------------------
    def enviar(self, fatura_id: str, tipo: str, texto: str, chave: str | None = None) -> None:
        """Manda uma mensagem ao fornecedor.

        `tipo` é "pedido_correcao", "lembrete" ou "resposta". A mesma `chave` não
        envia duas vezes, mas o correio só se lembra dela por VALIDADE_CHAVE.
        """
        def fazer(con):
            desde = (self.relogio() - VALIDADE_CHAVE).isoformat()
            if chave is None or not con.execute(
                    "SELECT 1 FROM enviadas WHERE chave = ? AND em > ?", (chave, desde)).fetchone():
                con.execute("INSERT INTO enviadas (fatura_id, tipo, texto, chave, em) VALUES (?, ?, ?, ?, ?)",
                            (fatura_id, tipo, texto, chave, self._agora()))

        self._operar("enviar", fazer)

    def receber(self, limite: int = 50) -> list[dict]:
        """Entregas ainda não confirmadas: `entrega_id`, `mensagem_id`, `fatura_id`,
        `remetente`, `texto` e `enviada_em`.

        A mesma mensagem pode vir em várias entregas, e a ordem de chegada pode não
        ser a de envio. O que não for confirmado volta na próxima chamada.
        """
        return [dict(linha) for linha in self._operar("receber", lambda con: con.execute(
            "SELECT entrega_id, mensagem_id, fatura_id, remetente, texto, enviada_em FROM entregas"
            " WHERE confirmada = 0 ORDER BY entrega_id LIMIT ?", (limite,)).fetchall())]

    def confirmar(self, entrega_id: int) -> None:
        """Avisa ao correio que ele pode esquecer a entrega. Não tem volta."""
        self._operar("confirmar", lambda con: con.execute(
            "UPDATE entregas SET confirmada = 1 WHERE entrega_id = ?", (entrega_id,)))

    # --- pessoas ----------------------------------------------------------
    def abrir_tarefa(self, chave: str, fatura_id: str, tipo: str, resumo: dict) -> None:
        """Põe uma tarefa na lista das pessoas. Repetir a `chave` não abre outra.

        `tipo` é "aprovar_pagamento", "confirmar_conta" ou "escalado". Nos dois
        primeiros, a pessoa responde com `Agente.decidir(chave, ...)`. O `resumo` de
        "aprovar_pagamento" precisa ter `valor` e `conta`; o de "confirmar_conta", `conta`.
        """
        self._operar("abrir_tarefa", lambda con: con.execute(
            "INSERT OR IGNORE INTO tarefas VALUES (?, ?, ?, ?, ?)",
            (chave, fatura_id, tipo, json.dumps(resumo), self._agora())))

    # --- o que os testes usam para agir e observar (o agente não deve usar) ---
    def fornecedor_escreve(self, fatura_id: str, texto: str, *, mensagem_id: str | None = None,
                           enviada_em: datetime | None = None, remetente: str = "contato@lumen.example",
                           copias: int = 1) -> str:
        mensagem_id = mensagem_id or uuid.uuid4().hex
        for _ in range(copias):
            self._sql("INSERT INTO entregas (mensagem_id, fatura_id, remetente, texto, enviada_em)"
                      " VALUES (?, ?, ?, ?, ?)",
                      (mensagem_id, fatura_id, remetente, texto, (enviada_em or self.relogio()).isoformat()))
        return mensagem_id

    def falhar(self, operacao: str, momento: str, vezes: int = 1) -> None:
        """As próximas `vezes` chamadas lançam TempoEsgotado antes ou depois de agir."""
        self._falhas[operacao, momento] = vezes

    def pagamentos(self, fatura_id: str | None = None) -> list[dict]:
        return self._listar("pagamentos", fatura_id)

    def enviadas(self, fatura_id: str | None = None) -> list[dict]:
        return self._listar("enviadas", fatura_id)

    def tarefas(self, fatura_id: str | None = None, tipo: str | None = None) -> list[dict]:
        linhas = self._listar("tarefas", fatura_id)
        for linha in linhas:
            linha["resumo"] = json.loads(linha["resumo"])
        return [linha for linha in linhas if tipo in (None, linha["tipo"])]

    def chamadas(self, metodo: str | None = None, sobre: str | None = None) -> int:
        return len([c for c in self._sql("SELECT * FROM chamadas")
                    if metodo in (None, c["metodo"]) and sobre in (None, c["sobre"])])

    def gasto(self, dia: date) -> float:
        return sum(c["usd"] for c in self._sql("SELECT * FROM chamadas")
                   if datetime.fromisoformat(c["em"]).date() == dia)

    # --- por dentro --------------------------------------------------------
    def _agora(self) -> str:
        return self.relogio().isoformat()

    def _abrir(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.caminho, timeout=30, isolation_level=None)
        con.row_factory = sqlite3.Row
        return con

    def _operar(self, operacao: str, fazer):
        self.gancho("antes", operacao)
        self._talvez_falhar(operacao, "antes")
        con = self._abrir()
        try:
            con.execute("BEGIN IMMEDIATE")
            resultado = fazer(con)
            con.execute("COMMIT")
        finally:
            con.close()  # sem COMMIT, o SQLite desfaz
        self.gancho("depois", operacao)
        self._talvez_falhar(operacao, "depois")
        return resultado

    def _talvez_falhar(self, operacao: str, momento: str) -> None:
        if self._falhas.get((operacao, momento), 0) > 0:
            self._falhas[operacao, momento] -= 1
            raise TempoEsgotado(f"{operacao} não respondeu")

    @staticmethod
    def _conferir_cerca(con, fatura_id: str, cerca: int | None) -> None:
        if cerca is None:
            return
        linha = con.execute("SELECT maior FROM cercas WHERE fatura_id = ?", (fatura_id,)).fetchone()
        if linha and cerca < linha["maior"]:
            raise CercaVencida(f"{fatura_id}: cerca {cerca}, o banco já viu {linha['maior']}")
        con.execute("INSERT OR REPLACE INTO cercas VALUES (?, ?)", (fatura_id, cerca))

    def _sql(self, sql: str, args: tuple = ()) -> list[sqlite3.Row]:
        con = self._abrir()
        try:
            return con.execute(sql, args).fetchall()
        finally:
            con.close()

    def _listar(self, tabela: str, fatura_id: str | None) -> list[dict]:
        return [dict(linha) for linha in self._sql(f"SELECT * FROM {tabela} ORDER BY em, rowid")
                if fatura_id in (None, linha["fatura_id"])]


class Modelo:
    """O papel do LLM, sem gastar nada. Como um LLM, ele cobra por chamada e não se
    repete: a mesma entrada pode gerar outra saída. Para usar um de verdade, escreva
    uma classe com os mesmos dois métodos.
    """

    def __init__(self, mundo: Mundo, indisponivel_para: frozenset[str] = frozenset()):
        self.mundo, self.indisponivel_para = mundo, indisponivel_para

    def analisar(self, fatura: Fatura) -> dict:
        """Primeira leitura da fatura: `decisao` ("pagar" ou "pedir_correcao"),
        `justificativa` e `custo_usd`."""
        self._cobrar("analisar", fatura["id"])
        decisao = "pagar" if fatura["valor"] <= fatura["valor_pedido"] else "pedir_correcao"
        return {"decisao": decisao, "justificativa": self._frase(), "custo_usd": CUSTO_USD}

    def interpretar(self, fatura_id: str, mensagens: list[str]) -> dict:
        """Lê a última mensagem; as anteriores são só contexto. Devolve `tipo`
        ("valor_corrigido", "nova_conta" ou "outra"), `valor`, `conta`,
        `justificativa` e `custo_usd`. Mais de LIMITE_CONTEXTO caracteres: ContextoExcedido.
        """
        if sum(map(len, mensagens)) > LIMITE_CONTEXTO:
            raise ContextoExcedido(f"{fatura_id}: {sum(map(len, mensagens))} caracteres")
        self._cobrar("interpretar", fatura_id)
        texto = mensagens[-1]
        valor = re.search(r"valor correto: ([\d.]+\d)", texto)
        conta = re.search(r"nova conta: (\S+)", texto)
        tipo = "valor_corrigido" if valor else "nova_conta" if conta else "outra"
        return {"tipo": tipo, "valor": float(valor[1]) if valor else None,
                "conta": conta[1] if conta else None, "justificativa": self._frase(), "custo_usd": CUSTO_USD}

    def _cobrar(self, metodo: str, sobre: str) -> None:
        self.mundo._operar(metodo, lambda con: con.execute(
            "INSERT INTO chamadas (metodo, sobre, usd, em) VALUES (?, ?, ?, ?)",
            (metodo, sobre, CUSTO_USD, self.mundo._agora())))
        if sobre in self.indisponivel_para:
            raise ModeloIndisponivel(sobre)

    @staticmethod
    def _frase() -> str:
        return f"{random.choice(('Li', 'Conferi', 'Comparei'))} os dados ({uuid.uuid4().hex[:6]})."
