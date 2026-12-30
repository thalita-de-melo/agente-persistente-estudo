"""Tarefas 11 a 16. Pronto quando: você responde às cinco perguntas de governança com evidências."""

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.postgres import PostgresSaver

from agente.classificador import ClassificadorDeRegras
from agente.controle import AgenteParado, Controle, LimiteDeGasto, avaliar, decidir_aprovacao, evidencias
from agente.grafo import construir_grafo, processar
from agente.helpdesk import Helpdesk
from agente.modelos import carregar_gabarito, carregar_jsonl
from apoio.dubles import ClassificadorFixo, Relogio, chamado


@pytest.fixture
def relogio():
    return Relogio()


@pytest.fixture
def helpdesk(tmp_path, relogio):
    return Helpdesk(tmp_path / "h.db", relogio)


def montar(helpdesk, classificador, **controle):
    return construir_grafo(InMemorySaver(), classificador, helpdesk, controle=Controle(**controle))


# --- aprovação humana ---------------------------------------------------------
@pytest.mark.parametrize("aprovado, tipo", [(True, "resposta"), (False, "escalado")])
def test_acao_sensivel_espera_uma_pessoa(tmp_path, postgres_url, aprovado, tipo):
    """A pausa e a retomada usam conexões diferentes, como em dois processos."""
    helpdesk, classificador = Helpdesk(tmp_path / "h.db"), ClassificadorFixo("acesso")
    with PostgresSaver.from_conn_string(postgres_url) as checkpointer:
        grafo = construir_grafo(checkpointer, classificador, helpdesk, controle=Controle())
        assert processar(grafo, chamado())["__interrupt__"]
        processar(grafo, chamado())  # o próximo tick passa por aqui de novo
        assert helpdesk.acoes() == []
    with PostgresSaver.from_conn_string(postgres_url) as checkpointer:
        grafo = construir_grafo(checkpointer, classificador, helpdesk, controle=Controle())
        decidir_aprovacao(grafo, "T-1", aprovado, por="Gilda Ramos")
    assert [a["tipo"] for a in helpdesk.acoes("T-1")] == [tipo]
    assert len(classificador.chamadas) == 1


def test_acao_comum_nao_espera(helpdesk):
    processar(montar(helpdesk, ClassificadorFixo("rede")), chamado())
    assert len(helpdesk.acoes("T-1")) == 1


# --- limite de gasto ------------------------------------------------------------
def test_limite_de_gasto(helpdesk, relogio):
    classificador = ClassificadorFixo(custo_usd=0.01)
    grafo = montar(helpdesk, classificador, limite_usd_dia=0.02)
    processar(grafo, chamado("T-1"))
    processar(grafo, chamado("T-2"))
    with pytest.raises(LimiteDeGasto):
        processar(grafo, chamado("T-3"))
    assert len(classificador.chamadas) == 2, "O limite precisa barrar antes de gastar."
    assert helpdesk.gasto_do_dia() == pytest.approx(0.02)

    relogio.agora = relogio.agora.replace(day=relogio.agora.day + 1)
    processar(grafo, chamado("T-3"))  # no dia seguinte, o chamado barrado continua
    assert len(helpdesk.acoes("T-3")) == 1


# --- botão de parada --------------------------------------------------------------
def test_parada_impede_chamado_novo(helpdesk):
    classificador = ClassificadorFixo()
    helpdesk.parar("teste")
    with pytest.raises(AgenteParado):
        processar(montar(helpdesk, classificador), chamado())
    assert classificador.chamadas == [] and helpdesk.acoes() == []


def test_parada_no_meio_impede_a_acao_e_religar_continua(helpdesk):
    classificador = ClassificadorFixo(ao_classificar=lambda: helpdesk.parar("resposta estranha"))
    grafo = montar(helpdesk, classificador)
    with pytest.raises(AgenteParado):
        processar(grafo, chamado())
    assert helpdesk.acoes() == []
    helpdesk.religar()
    processar(grafo, chamado())
    assert len(helpdesk.acoes("T-1")) == 1
    assert len(classificador.chamadas) == 1


def test_parada_vale_tambem_depois_da_aprovacao(helpdesk):
    grafo = montar(helpdesk, ClassificadorFixo("acesso"))
    processar(grafo, chamado())
    helpdesk.parar("teste")
    with pytest.raises(AgenteParado):
        decidir_aprovacao(grafo, "T-1", True, por="Gilda Ramos")
    assert helpdesk.acoes() == []


# --- avaliação ----------------------------------------------------------------------
def test_avaliacao_com_20_casos_separados():
    casos, gabarito = carregar_jsonl("avaliacao.jsonl"), carregar_gabarito("avaliacao_gabarito.jsonl")
    resultado = avaliar(ClassificadorDeRegras(), casos, gabarito)
    assert resultado["total"] == 20
    assert resultado["acerto"] == pytest.approx(0.7)
    assert len(resultado["erros"]) == 6
    assert {"id": "AV-002", "esperado": "financeiro", "obtido": "equipamento"} in resultado["erros"]


# --- traces -------------------------------------------------------------------------
def test_trace_no_langfuse_identifica_o_chamado(helpdesk):
    """Usa o SDK de verdade, mas guarda os spans na memória em vez de enviá-los."""
    from langfuse import Langfuse
    from langfuse.langchain import CallbackHandler
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    exportador = InMemorySpanExporter()
    cliente = Langfuse(public_key="pk-teste", secret_key="sk-teste", base_url="http://localhost:9",
                       span_exporter=exportador, tracer_provider=TracerProvider())
    processar(montar(helpdesk, ClassificadorFixo()), chamado(), [CallbackHandler(public_key="pk-teste")])
    cliente.flush()
    spans = exportador.get_finished_spans()
    assert len(spans) >= 3, "Esperava o grafo e pelo menos dois nós."
    assert any("T-1" == s.attributes.get("session.id") for s in spans), (
        "O trace não diz de qual chamado é. Veja langfuse_session_id em config_do_chamado."
    )


# --- as cinco perguntas ---------------------------------------------------------------
def test_cinco_perguntas_com_evidencias(helpdesk):
    grafo = montar(helpdesk, ClassificadorFixo("acesso"))
    processar(grafo, chamado())
    decidir_aprovacao(grafo, "T-1", True, por="Gilda Ramos")
    provas = evidencias(grafo, helpdesk, "T-1")
    assert set(provas) == {"agente", "em_nome_de", "autorizacao", "passos", "como_interromper"}
    assert provas["agente"] == "agente-chamados@0.1.0"
    assert provas["em_nome_de"] == "Aline Prado"
    assert "Gilda Ramos" in str(provas["autorizacao"])
    assert len(provas["passos"]) >= 2
    assert provas["como_interromper"]
