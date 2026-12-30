import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

import psycopg
import pytest

from apoio.cenario import Cena, recolher_mortos

URL_PADRAO = "postgresql://kit:kit@localhost:5433/kit"
TESTES = Path(__file__).parent


@pytest.fixture
def dsn():
    """Um schema vazio por teste. Quem esperar mais de 5 s por uma trava recebe um erro."""
    base = os.environ.get("DATABASE_URL", URL_PADRAO)
    schema = f"teste_{uuid.uuid4().hex[:12]}"
    try:
        con = psycopg.connect(base, autocommit=True, connect_timeout=5)
    except psycopg.OperationalError as erro:
        pytest.fail(f"Postgres fora do ar. Rode: docker compose up -d\n{erro}", pytrace=False)
    with con:
        con.execute(f'CREATE SCHEMA "{schema}"')
    opcoes = f"-csearch_path%3D{schema}%20-clock_timeout%3D5000"
    yield f"{base}{'&' if '?' in base else '?'}options={opcoes}"
    recolher_mortos()
    with psycopg.connect(base, autocommit=True) as con:
        # Encerra só as conexões que ainda seguram algo deste teste.
        con.execute("SELECT pg_terminate_backend(l.pid) FROM pg_locks l JOIN pg_class c ON c.oid = l.relation"
                    " JOIN pg_namespace n ON n.oid = c.relnamespace"
                    " WHERE n.nspname = %s AND l.pid <> pg_backend_pid()", (schema,))
        con.execute(f'DROP SCHEMA "{schema}" CASCADE')


@pytest.fixture
def cena(tmp_path, dsn):
    return Cena(tmp_path, dsn)


@pytest.fixture
def em_outro_processo(tmp_path, dsn):
    """Roda o agente em um processo próprio e devolve o código de saída (9 = morreu)."""
    def rodar(fatura, por_dias=3, ponto=None, sql=None):
        plano = {"pasta": str(tmp_path), "dsn": dsn, "fatura": fatura, "dias": por_dias,
                 "ponto": ponto, "sql": sql}
        ambiente = os.environ | {"PYTHONPATH": os.pathsep.join([str(TESTES.parent / "src"), str(TESTES)])}
        fim = subprocess.run([sys.executable, "-m", "apoio.processo", json.dumps(plano)],
                             env=ambiente, cwd=TESTES, capture_output=True, text=True, timeout=120)
        assert fim.returncode in (0, 9), fim.stderr[-3000:]
        return fim.returncode

    return rodar
