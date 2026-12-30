"""Tarefa 7. Um caso que vive muito não pode ficar cada vez mais pesado nem perder o rastro."""

from datetime import timedelta

import psycopg

from apoio.cenario import dias, fatura

RUIDO = "Olá! Ainda estamos conferindo a fatura com o nosso financeiro. " * 3


def bytes_vivos(dsn):
    with psycopg.connect(dsn, autocommit=True) as con:
        tabelas = con.execute("SELECT format('%I.%I', schemaname, tablename) FROM pg_tables"
                              " WHERE schemaname = current_schema()").fetchall()
        return sum(con.execute(f"SELECT COALESCE(SUM(pg_column_size(t.*)), 0) FROM {t} t").fetchone()[0]
                   for (t,) in tabelas)


def test_trezentas_mensagens(cena, dsn):
    agente = cena.agente(limite_usd_dia=100.0)
    agente.abrir_caso(fatura(valor=950.0, valor_pedido=800.0))
    cena.correr(agente, timedelta(hours=1))

    def conversar(quantas):
        for n in range(quantas):
            cena.mundo.fornecedor_escreve("F-1", f"{RUIDO} ({n})")
            cena.correr(agente, timedelta(hours=2), timedelta(hours=2))

    conversar(100)
    com_100 = bytes_vivos(dsn)
    conversar(200)
    por_mensagem = (bytes_vivos(dsn) - com_100) / 200
    assert por_mensagem < 400, f"Cada mensagem deixa {por_mensagem:.0f} bytes no seu banco."

    assert agente.estado("F-1")["situacao"] == "esperando_fornecedor"
    cena.mundo.fornecedor_escreve("F-1", "valor correto: 800.00")
    cena.correr(agente, dias(1))
    assert len(cena.mundo.pagamentos()) == 1

    passos = agente.historico("F-1")
    assert [p["em"] for p in passos] == sorted(p["em"] for p in passos)
    [pago] = [p for p in passos if p["tipo"] == "pagamento"]
    real = cena.mundo.pagamentos()[0]
    assert {k: pago[k] for k in ("valor", "conta", "comprovante")} == {
        k: real[k] for k in ("valor", "conta", "comprovante")}
    assert any(p["tipo"] == "pedido_correcao" for p in passos), "Podou também o que explica o caso."


def test_historico_nao_repete_um_passo_refeito(cena):
    import pytest

    from apoio.cenario import Queda, cair_em

    agente = cena.agente(gancho=cair_em("depois", "enviar"))
    agente.abrir_caso(fatura(valor=950.0, valor_pedido=800.0))
    with pytest.raises(Queda):
        agente.tick()
    agente = cena.agente()
    cena.correr(agente, timedelta(hours=2))
    assert [p["tipo"] for p in agente.historico("F-1")].count("pedido_correcao") == 1
