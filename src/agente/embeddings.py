"""PRONTO. Dois jeitos de transformar texto em vetor.

- `EmbeddingLexical`: compara palavras. Roda offline e dá sempre o mesmo resultado; os testes usam este.
- `EmbeddingSemantico`: compara significado, com um modelo multilíngue local. Baixa o modelo no primeiro uso.

As notas de similaridade dos dois não são comparáveis. Ao trocar, recalibre o limiar da memória
e use outra coleção no Qdrant, porque o tamanho do vetor também muda.
"""

from __future__ import annotations

import math
import zlib
from typing import Protocol

from .classificador import normalizar

VAZIAS = frozenset(
    "a o as os um uma de do da dos das em no na nos nas e ou que para por com sem se ao meu minha "
    "meus minhas eu ele ela esta estao foi e nao ja mais quando".split()
)


class Embedding(Protocol):
    dimensao: int

    def vetor(self, texto: str) -> list[float]: ...


class EmbeddingLexical:
    dimensao = 1024

    def vetor(self, texto: str) -> list[float]:
        v = [0.0] * self.dimensao
        for palavra in normalizar(texto).split():
            if palavra not in VAZIAS:
                v[zlib.crc32(palavra[:5].encode()) % self.dimensao] += 1.0
        norma = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norma for x in v]


class EmbeddingSemantico:
    MODELO = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    dimensao = 384

    def __init__(self):
        from fastembed import TextEmbedding

        self._modelo = TextEmbedding(self.MODELO)

    def vetor(self, texto: str) -> list[float]:
        return next(iter(self._modelo.embed([texto]))).tolist()
