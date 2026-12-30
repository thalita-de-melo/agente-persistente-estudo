# Agente persistente: projeto de estudo

Um agente que cuida de faturas por semanas e continua correto quando o processo morre, o banco não responde, a pessoa demora, o código muda e outro trabalhador assume no meio.

O foco é só a persistência. O projeto supõe que você já conhece Python, Docker, bancos de dados e o básico de LangGraph.

**Por onde começar:** leia `src/agente/mundo.py` e abra [TAREFAS.md](TAREFAS.md). São dez tarefas sobre o mesmo agente. Cada uma segue cinco passos: prever, perguntar, construir, quebrar e explicar.

## O que já vem pronto

- `src/agente/mundo.py`: banco, correio, pessoas e modelo, com defeitos de propósito.
- `src/agente/contratos.py`: tipos, prazos e limites.
- `tests/`: os testes de cada tarefa. Eles matam processos, pausam trabalhadores e simulam um mês em segundos.

## O que você escreve

`src/agente/agente.py`. Só os métodos públicos são fixos. O desenho do banco, do grafo e dos módulos é seu.

## Cuidados

- Todos os dados são fictícios, e nenhum teste chama um LLM.
- A senha do `docker-compose.yml` serve apenas para o seu computador.
- Não publique o arquivo `.env`.

A versão anterior, com 18 tarefas introdutórias, está no [histórico do repositório](https://github.com/thalita-de-melo/agente-persistente-estudo/tree/b0f06f7).
