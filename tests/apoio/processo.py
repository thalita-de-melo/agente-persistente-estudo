"""Processo separado que abre uma fatura, trabalha e pode morrer sem aviso no meio."""

import itertools
import json
import os
import sys
from datetime import timedelta
from pathlib import Path

import psycopg

from apoio.cenario import Cena, dias


def morrer():
    os._exit(9)


def contar_sql(morrer_antes_do=None):
    """Conta os comandos SQL do agente e, se pedido, mata o processo antes do n-ésimo."""
    conta = [0]

    def embrulhar(original):
        def metodo(self, *args, **kwargs):
            conta[0] += 1
            if conta[0] == morrer_antes_do:
                morrer()
            return original(self, *args, **kwargs)
        return metodo

    psycopg.Cursor.execute = embrulhar(psycopg.Cursor.execute)
    psycopg.Cursor.executemany = embrulhar(psycopg.Cursor.executemany)
    return conta


def main(plano):
    pasta = Path(plano["pasta"])
    vistas = itertools.count(1)

    def gancho(momento, operacao):
        if [momento, operacao] == plano.get("ponto") and next(vistas) == 1:
            morrer()

    cena = Cena(pasta, plano["dsn"])
    agente = cena.agente("processo-1", gancho)
    conta = contar_sql(plano.get("sql"))  # só depois de o banco estar preparado
    agente.abrir_caso(plano["fatura"])
    cena.correr(agente, dias(plano["dias"]), timedelta(hours=1))
    (pasta / "sql.txt").write_text(str(conta[0]))


if __name__ == "__main__":
    main(json.loads(sys.argv[1]))
