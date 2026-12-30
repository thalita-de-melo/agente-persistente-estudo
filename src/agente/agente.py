"""SEU. O agente persistente.

Os testes só conhecem os métodos públicos abaixo e o que aparece no `Mundo`. Tabelas,
grafo, nós, módulos e nomes internos são decisão sua. Cada tarefa acrescenta exigências;
a assinatura já traz tudo o que as próximas vão usar.
"""

from __future__ import annotations

from .contratos import Config, Fatura, Relogio
from .mundo import Modelo, Mundo


class Agente:
    """Um trabalhador. Vários podem usar o mesmo `dsn` ao mesmo tempo, em processos
    diferentes. Nada que importe pode existir só na memória deste objeto.
    """

    def __init__(self, dsn: str, mundo: Mundo, modelo: Modelo, relogio: Relogio,
                 nome: str = "a", versao: int = 1, config: Config = Config()):
        """Conecta e prepara o banco. Criar de novo sobre um banco em uso não perde nada."""
        raise NotImplementedError("Tarefa 1: implemente o Agente em src/agente/agente.py")

    def abrir_caso(self, fatura: Fatura) -> None:
        """Passa a cuidar da fatura. Abrir a mesma de novo não muda nada. (Tarefa 1)"""
        raise NotImplementedError("Tarefa 1")

    def tick(self) -> None:
        """Faz tudo o que está devido agora, em todos os casos, e volta sem dormir.

        O problema de um caso não atrapalha os outros nem sai daqui como `Exception`. (Tarefa 1)
        """
        raise NotImplementedError("Tarefa 1")

    def estado(self, fatura_id: str) -> dict:
        """Ao menos `situacao` (veja `Situacao`) e `valor`, o valor atual. (Tarefa 1)"""
        raise NotImplementedError("Tarefa 1")

    def decidir(self, chave: str, aprovado: bool, por: str) -> str:
        """Registra a resposta de uma pessoa à tarefa `chave`. Quem age é o `tick`.

        Devolve "aceita", "repetida", "conflito" ou "vencida". (Tarefa 4; também 6 e 8)
        """
        raise NotImplementedError("Tarefa 4")

    def historico(self, fatura_id: str) -> list[dict]:
        """O que o agente fez no caso, em ordem. Cada item tem ao menos `em` e `tipo`;
        o de tipo "pagamento" tem também `valor`, `conta` e `comprovante`. (Tarefa 7)"""
        raise NotImplementedError("Tarefa 7")

    def esquecer(self, fornecedor: str) -> None:
        """Apaga os dados pessoais do fornecedor. Lança CasoAberto se houver caso em
        andamento. (Tarefa 8)"""
        raise NotImplementedError("Tarefa 8")

    def parar(self, motivo: str) -> None:
        """Botão de parada: vale para todos os trabalhadores. (Tarefa 9)"""
        raise NotImplementedError("Tarefa 9")

    def religar(self) -> None:
        """Desfaz `parar`. (Tarefa 9)"""
        raise NotImplementedError("Tarefa 9")

    def fechar(self) -> None:
        """Fecha as conexões. Quem morre não chama este método. (Tarefa 1)"""
        raise NotImplementedError("Tarefa 1")
