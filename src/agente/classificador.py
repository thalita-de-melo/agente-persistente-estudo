"""PRONTO. Classificador de regras: grátis, determinístico e com erros de propósito.

Ele ocupa o lugar do LLM para você testar a persistência sem gastar nada.
Quando os testes passarem, escreva o seu `ClassificadorLLM` com o mesmo método
`classificar` e troque-o em `rodar.py`. O resto do agente não precisa mudar.
"""

from __future__ import annotations

import re
import unicodedata

from .modelos import Chamado, Decisao, texto_do_chamado

PALAVRAS = {
    "acesso": ("senha", "login", "acesso", "permissao", "bloqueada", "bloqueado", "autenticador"),
    "equipamento": ("notebook", "monitor", "teclado", "mouse", "impressora", "bateria", "headset"),
    "sistema": ("erro", "sistema", "aplicativo", "tela", "relatorio", "travou", "atualizacao"),
    "rede": ("internet", "wifi", "vpn", "rede", "conexao", "sinal"),
    "financeiro": ("reembolso", "pagamento", "boleto", "adiantamento", "nota fiscal"),
    "dados_pessoais": ("lgpd", "dados pessoais", "cpf", "exclusao dos meus dados"),
}


def normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9 ]+", " ", sem_acento.lower())


class ClassificadorDeRegras:
    """Conta palavras-chave. Se receber exemplos, segue o primeiro, como um LLM faria."""

    def __init__(self, custo_usd: float = 0.0):
        self.custo_usd = custo_usd

    def classificar(self, chamado: Chamado, exemplos: list[dict] | None = None) -> Decisao:
        if exemplos:
            categoria, confianca = exemplos[0]["categoria"], 0.95
            motivo = "Segui a correção humana de um chamado parecido."
        else:
            texto = f" {normalizar(texto_do_chamado(chamado))} "
            pontos = {
                categoria: sum(f" {palavra} " in texto for palavra in palavras)
                for categoria, palavras in PALAVRAS.items()
            }
            ordem = sorted(pontos, key=pontos.get, reverse=True)
            categoria = ordem[0]
            empate = pontos[ordem[0]] == pontos[ordem[1]]
            confianca = 0.4 if empate else 0.9
            motivo = f"Palavras-chave por categoria: {pontos}"
        return Decisao(
            categoria=categoria,
            confianca=confianca,
            resposta=f"Recebemos seu chamado de {categoria} e já iniciamos o atendimento.",
            justificativa=motivo,
            custo_usd=self.custo_usd,
        )
