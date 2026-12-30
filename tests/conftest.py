import os
import uuid

import psycopg
import pytest

URL_PADRAO = "postgresql://kit:kit@localhost:5433/kit"


@pytest.fixture
def postgres_url():
    """Um schema vazio por teste, com as tabelas do checkpointer. Some no fim."""
    from langgraph.checkpoint.postgres import PostgresSaver

    base = os.environ.get("DATABASE_URL", URL_PADRAO)
    schema = f"teste_{uuid.uuid4().hex[:12]}"
    try:
        con = psycopg.connect(base, autocommit=True, connect_timeout=5)
    except psycopg.OperationalError as erro:
        pytest.fail(f"Postgres fora do ar. Rode: docker compose up -d\n{erro}", pytrace=False)
    with con:
        con.execute(f'CREATE SCHEMA "{schema}"')
    url = f"{base}{'&' if '?' in base else '?'}options=-csearch_path%3D{schema}"
    with PostgresSaver.from_conn_string(url) as checkpointer:
        checkpointer.setup()
    yield url
    with psycopg.connect(base, autocommit=True) as con:
        con.execute(f'DROP SCHEMA "{schema}" CASCADE')
