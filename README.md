# Agente persistente: kit de estudo

Você vai construir um agente que cuida de uma fila de chamados fictícios, lembra das correções que recebe e continua trabalhando depois de cair. O kit traz o ambiente, os dados e os testes. A lógica do agente é sua.

**Objetivo do agente:** acertar a categoria de 90% dos chamados e escalar os que tiver dúvida. O classificador de regras que vem pronto acerta 72% dos 50 chamados.

**Por onde começar:** abra [TAREFAS.md](TAREFAS.md) e siga na ordem, no seu ritmo.

**Como estudar:** cada tarefa segue cinco passos: prever, perguntar, construir, quebrar e explicar. Ela traz perguntas para responder antes de codar, o que fazer à mão e o que delegar à IA, e uma ficha de conceito para você preencher.

## O que já vem pronto

- `dados/`: 50 chamados para trabalhar e 20 separados para a avaliação, com gabarito. Tudo é inventado.
- `src/agente/helpdesk.py`: o sistema de chamados, em SQLite. O que o agente grava nele não volta atrás.
- `src/agente/classificador.py`: classificador de regras, grátis e com erros de propósito. Ele ocupa o lugar do LLM.
- `src/agente/embeddings.py`: um embedding lexical, que roda offline, e um semântico.
- `src/agente/rodar.py`: liga tudo e traz os comandos para enviar, corrigir, aprovar e parar.

## O que você escreve

`grafo.py`, `memoria.py`, `servico.py` e `controle.py`, em `src/agente/`. Eles começam com `NotImplementedError`, e a mensagem diz de qual tarefa é. Mantenha os nomes e as assinaturas das funções, porque os testes dependem deles.

## Cuidados

- Estamos usando dados ficticios.
- As senhas do `docker-compose.yml` servem apenas para o seu computador.
- Não publique o arquivo `.env`.
