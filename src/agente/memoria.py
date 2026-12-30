"""EXERCÍCIO da tarefa 5: correções humanas guardadas no Qdrant."""

from __future__ import annotations

from datetime import datetime

from qdrant_client import QdrantClient

from .embeddings import Embedding
from .modelos import Chamado


class MemoriaCorrecoes:
    def __init__(self, cliente: QdrantClient, embedding: Embedding,
                 colecao: str = "correcoes", limiar: float = 0.5):
        """Guarde os parâmetros e crie a coleção se ela ainda não existir."""
        raise NotImplementedError("Tarefa 5: implemente a memória em src/agente/memoria.py")

    def registrar(self, chamado: Chamado, categoria_correta: str, origem: str, quando: datetime) -> None:
        """Salva a correção com `chamado_id`, `texto`, `categoria`, `origem` e `data` (ISO 8601).

        Corrigir de novo o mesmo chamado substitui a correção anterior.
        """
        raise NotImplementedError("Tarefa 5: implemente registrar")

    def buscar(self, chamado: Chamado, limite: int = 3) -> list[dict]:
        """Devolve as correções parecidas (similaridade >= limiar), com os campos acima.

        Se elas discordarem entre si, a mais recente vem primeiro.
        """
        raise NotImplementedError("Tarefa 5: implemente buscar")
