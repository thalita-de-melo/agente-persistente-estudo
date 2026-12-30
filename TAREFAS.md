# Tarefas

Siga na ordem e troque ☐ por ☑ no que terminar. Cada tarefa está pronta quando o teste dela passa.

Este guia parte do princípio de que é a primeira vez que você vê esses assuntos. Cada tarefa tem:

- **O que você vai aprender**: o conceito por trás da tarefa, em poucas linhas.
- **Onde mexer**: o arquivo e as funções que você escreve.
- **O que o teste confere**: o comportamento que o teste exige, em português.
- **Caminho sugerido**: os passos, na ordem, sem o código pronto.
- **Para estudar**: os links, com a parte da página que interessa.
- **Dica**: uma pergunta para quando você travar. Ela aponta o caminho sem dar a resposta.

---

## Antes de começar: como estudar com este kit

### Os testes são o enunciado mais preciso

Cada tarefa tem um teste em `tests/`. **Abra o teste antes de escrever código.** Os `assert` dizem exatamente o que o seu código precisa fazer. Por exemplo, em [tests/test_estado.py](tests/test_estado.py), a linha `assert len(classificador.chamadas) == 1` quer dizer que o classificador só pode ser chamado uma vez.

Comandos de pytest que você vai usar o tempo todo:

| Comando | O que faz |
|---|---|
| `pytest tests/test_estado.py` | Roda todos os testes de um arquivo |
| `pytest tests/test_estado.py -k responde` | Roda só os testes cujo nome contém `responde` |
| `pytest ... -x` | Para no primeiro teste que falhar |
| `pytest ... -v` | Mostra o nome de cada teste e se passou |
| `pytest ... -s` | Mostra os seus `print()`, ótimo para investigar |

Para estudar: [Primeiros passos com pytest](https://docs.pytest.org/en/stable/getting-started.html) e [como escolher quais testes rodar](https://docs.pytest.org/en/stable/how-to/usage.html) (veja "Specifying which tests to run").

### Dublês de teste

Os testes não usam um LLM de verdade. Eles usam **dublês** (em inglês, *test doubles*): objetos falsos que se comportam de um jeito previsível. Estão em [tests/apoio/dubles.py](tests/apoio/dubles.py) e vale ler o arquivo inteiro, que é curto:

- `ClassificadorFixo`: devolve sempre a mesma decisão e anota cada chamada em `self.chamadas`. É assim que o teste descobre se você classificou duas vezes.
- `Relogio`: um relógio falso que o teste adianta como quiser. É assim que o teste simula um dia inteiro em segundos.
- `HelpdeskQueCai`: mata o processo no meio do trabalho, para testar se o agente sobrevive.

### O que já vem pronto e você vai usar

- [src/agente/modelos.py](src/agente/modelos.py): os tipos `Chamado` e `Decisao`, as categorias e as constantes `LIMIAR_CONFIANCA` (0,7) e `META_ACERTO` (0,9).
- [src/agente/helpdesk.py](src/agente/helpdesk.py): o "sistema de chamados". Leia os métodos: `adicionar`, `pendentes`, `responder`, `escalar`, `acoes`, `revisar`, `registrar_gasto`, `parar`. Tudo o que o agente faz no mundo passa por aqui.
- [src/agente/classificador.py](src/agente/classificador.py): o classificador de regras, que faz o papel do LLM.

### Glossário rápido

| Termo | O que significa aqui |
|---|---|
| **Agente** | Um programa que recebe uma tarefa, decide o que fazer e age sozinho. Aqui: lê um chamado, classifica e responde ou escala. |
| **Grafo** | O fluxo do agente desenhado como caixas (**nós**) ligadas por setas (**arestas**). Cada nó é uma função Python. |
| **Estado** | O dicionário que passa de nó em nó. Cada nó lê o estado e devolve as partes que mudou. |
| **Checkpoint** | Uma "foto" do estado salva depois de cada passo. Se o processo cair, o agente continua da última foto. |
| **Checkpointer** | Quem guarda as fotos: na memória (`InMemorySaver`) ou no Postgres (`PostgresSaver`). |
| **Thread** | A sequência de checkpoints de uma conversa. Aqui, **um chamado = uma thread**, identificada pelo id do chamado. |
| **Efeito colateral** | Algo que o agente faz fora dele e que não volta atrás, como gravar uma resposta no helpdesk. |
| **Idempotência** | Fazer a mesma operação duas vezes dá o mesmo resultado que fazer uma vez. É o que impede respostas duplicadas. |
| **Embedding** | Um texto transformado em uma lista de números (um vetor). Textos parecidos viram vetores próximos. |
| **Webhook** | Um endereço HTTP que outro sistema chama para avisar que algo aconteceu, por exemplo "chegou um chamado novo". |
| **Interrupt** | Uma pausa no grafo que espera uma pessoa decidir antes de continuar. |
| **Trace** | O registro de tudo o que o agente fez em uma execução, passo a passo, para você inspecionar depois. |

---

## Preparar

### ☐ 1. Subir o ambiente

**O que você vai aprender:** a isolar as dependências do projeto em um ambiente virtual e a subir bancos de dados com Docker, sem instalar nada no seu sistema.

**O que cada peça faz:**
- **Ambiente virtual (`.venv`)**: uma pasta com um Python só deste projeto, para as bibliotecas não se misturarem com as de outros projetos.
- **`pip install -e ".[dev]"`**: instala o projeto e as dependências listadas em [pyproject.toml](pyproject.toml). O `-e` (editável) faz as suas mudanças em `src/` valerem na hora, sem reinstalar. O `[dev]` inclui o pytest.
- **Docker Compose**: sobe dois serviços descritos em [docker-compose.yml](docker-compose.yml): o **Postgres**, onde o LangGraph salva os checkpoints, e o **Qdrant**, o banco de vetores da memória.

**Passos.** Você precisa de Python 3.11 ou mais novo e do Docker Desktop aberto.

```bash
python -m venv .venv
source .venv/bin/activate        # Git Bash no Windows: source .venv/Scripts/activate
                                 # PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
docker compose up -d
docker compose ps                # os dois serviços devem aparecer como "running"
pytest tests/test_ambiente.py
```

Se o PowerShell recusar o `Activate.ps1`, rode uma vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

**O que o teste confere:** que os dados estão no lugar, que o classificador de regras acerta 36 de 50 chamados (72%), que o helpdesk não repete uma ação com a mesma `chave` e que o Postgres responde na porta 5433.

**Para estudar:**
- [venv, na documentação do Python](https://docs.python.org/3/library/venv.html): leia só a introdução e "Creating virtual environments".
- [Primeiros passos com Docker Compose](https://docs.docker.com/compose/gettingstarted/): basta entender o que são `services`, `ports` e `volumes`.

**Se der erro:** "Postgres fora do ar" quer dizer que o Docker não subiu. Abra o Docker Desktop e rode `docker compose up -d` de novo.

---

## Salvar o estado e retomar

Neste bloco você monta o "esqueleto" do agente com o **LangGraph**, uma biblioteca para escrever agentes como grafos. O foco é a **persistência**: o agente salva o progresso a cada passo e, se o processo cair, continua de onde parou, sem repetir nada.

**Leia antes, nesta ordem:**
1. [Visão geral do LangGraph](https://docs.langchain.com/oss/python/langgraph/overview): para entender a ideia geral.
2. [Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api): leia "State", "Nodes", "Edges" e "Compiling your graph". É a base das tarefas 2 a 4.
3. [Persistência](https://docs.langchain.com/oss/python/langgraph/persistence): leia "Threads", "Checkpoints" e "Get state". É a base da tarefa 3.
4. [Checkpointers](https://docs.langchain.com/oss/python/langgraph/checkpointers): veja como usar o `InMemorySaver` e o `PostgresSaver`.
5. [Durable execution](https://docs.langchain.com/oss/python/langgraph/durable-execution): leia "Durability modes" e "Determinism and consistent replay". É a base da tarefa 4.

### ☐ 2. Classificar e agir

**O que você vai aprender:** a montar um grafo com dois nós, a passar dados entre eles pelo estado e a escolher a ação com base na confiança do modelo.

**Onde mexer:** [src/agente/grafo.py](src/agente/grafo.py), funções `construir_grafo` e `processar`. O `Estado` e o `config_do_chamado` já estão prontos.

**Como o agente deve funcionar:**

```
chamado ──► [classificar] ──► [agir] ──► fim
               │                 │
               │                 ├─ confiança >= 0,7 → helpdesk.responder(...)
               │                 └─ confiança <  0,7 → helpdesk.escalar(...)
               └─ classificador.classificar(chamado) → grava a Decisao no estado
```

"Escalar" quer dizer passar o chamado para uma pessoa, porque o agente não tem certeza.

**O que o teste confere** ([tests/test_estado.py](tests/test_estado.py), `test_responde_com_certeza_e_escala_com_duvida`):
- Com confiança 0,95 e com exatamente 0,7, o helpdesk recebe uma `resposta`.
- Com 0,69, recebe um `escalado`.
- `processar` devolve um dicionário com `decisao`, ou seja, o estado final.

**Caminho sugerido:**
1. Crie um `StateGraph(Estado)`.
2. Escreva duas funções internas, uma para cada nó. Cada uma recebe o `estado` e devolve um dicionário só com o que mudou. Por exemplo, o nó de classificar devolve `{"decisao": ...}`.
3. Ligue os nós com arestas: `START` → classificar → agir → `END`.
4. Compile com `compile(checkpointer=checkpointer)`.
5. Em `processar`, chame `grafo.invoke(...)` passando o estado inicial e `config_do_chamado(chamado["id"], callbacks)`. O `config` diz ao LangGraph de qual thread é este chamado.
6. Use a constante `LIMIAR_CONFIANCA` de `modelos.py` em vez de escrever 0.7 no código.

**Teste:** `pytest tests/test_estado.py -k responde`

### ☐ 3. Não refazer um chamado concluído

**O que você vai aprender:** a consultar o checkpoint antes de rodar, para o agente saber em que ponto cada chamado está.

**Por que importa:** o serviço vai chamar `processar` várias vezes para o mesmo chamado, por exemplo depois de reiniciar. Um chamado concluído não pode ser classificado de novo (custa dinheiro com um LLM de verdade) nem respondido duas vezes (o cliente receberia duas respostas).

**Onde mexer:** `processar`, em [src/agente/grafo.py](src/agente/grafo.py). Leia a docstring: ela descreve as três situações possíveis.

**O que o teste confere** (`test_chamado_concluido_nao_e_refeito`):
- Na segunda chamada a `processar`, o resultado é igual ao da primeira.
- O classificador foi chamado só uma vez.
- Só existe uma ação no helpdesk.

**Caminho sugerido:**
1. No começo de `processar`, consulte o checkpoint com `grafo.get_state(config)`.
2. Imprima o resultado (`print`, rodando o teste com `-s`) para um chamado que nunca rodou e para um que já terminou. Compare os campos `values` e `next`.
3. Decida o que fazer em cada caso.

**Para estudar:** em [Persistência](https://docs.langchain.com/oss/python/langgraph/persistence), a seção "Get state" mostra o que é o `StateSnapshot` e o que significam `values` e `next`.

**Teste:** `pytest tests/test_estado.py -k concluido`

**Dica:** o que `get_state(config).next` mostra em um chamado novo, em um interrompido e em um concluído?

### ☐ 4. Derrubar o processo e retomar

**O que você vai aprender:** **execução durável**, isto é, como um agente sobrevive a uma queda sem perder trabalho e sem fazer nada duas vezes. É o conceito central deste kit.

**Como o teste funciona** (`test_derruba_no_meio_da_fila_e_retoma`). Leia também [tests/apoio/trabalhador.py](tests/apoio/trabalhador.py):
1. Coloca os 50 chamados na fila.
2. Inicia um **processo separado**, que salva os checkpoints no Postgres, e o mata de surpresa no 25º chamado.
   - Variação `antes`: o processo morre logo antes de gravar a ação. A classificação já aconteceu, mas a resposta não.
   - Variação `depois`: o processo morre logo depois de gravar a ação, antes de o LangGraph salvar o checkpoint. A resposta foi gravada, mas o agente "não sabe" disso.
3. Inicia outro processo, que atende os pendentes e, de propósito, chama `processar` de novo para **todos** os 50.
4. Confere que cada chamado tem **exatamente uma** ação e foi classificado **exatamente uma** vez.

**Onde mexer:** `construir_grafo` e `processar`, em [src/agente/grafo.py](src/agente/grafo.py). Este teste precisa do Postgres no ar (`docker compose up -d`).

**Os dois problemas que você vai resolver:**
- **Queda antes da ação:** para não classificar de novo, o checkpoint da classificação precisa estar salvo no banco **antes** de o nó de agir começar. E, ao retomar, o grafo precisa continuar do ponto salvo, não começar do zero.
- **Queda depois da ação:** o LangGraph não sabe que a ação aconteceu, então vai rodar o nó de agir de novo. Isso é inevitável. A saída é fazer a ação ser **idempotente**: repetir não deve criar uma segunda resposta.

**Para estudar:**
- [Durable execution](https://docs.langchain.com/oss/python/langgraph/durable-execution): "Durability modes" e "Resuming workflows".
- [Idempotência, no blog da Stripe](https://stripe.com/blog/idempotency): o texto clássico, em inglês, sobre por que sistemas reais usam "chaves de idempotência".
- A docstring de [src/agente/helpdesk.py](src/agente/helpdesk.py) e o teste `test_helpdesk_usa_a_chave_para_nao_repetir`, em [tests/test_ambiente.py](tests/test_ambiente.py).

**Teste:** `pytest tests/test_estado.py`

**Dica para a queda antes da ação:** quando o LangGraph grava o checkpoint? Compare os valores do parâmetro `durability` de `invoke`. E o que acontece se a entrada for `None`?

**Dica para a queda depois da ação:** o nó vai rodar de novo. O que o `Helpdesk` oferece para que repetir não cause dano?

---

## Lembrar das correções

Até aqui o agente erra sempre do mesmo jeito. Neste bloco ele ganha **memória de longo prazo**: quando uma pessoa corrige uma classificação, o agente guarda a correção e a consulta antes de decidir sobre um chamado parecido.

**Como a memória funciona:**
1. O texto do chamado vira um **vetor** (embedding). O kit já traz o `EmbeddingLexical`, em [src/agente/embeddings.py](src/agente/embeddings.py), que compara palavras.
2. O vetor é guardado no **Qdrant**, um banco feito para achar vetores parecidos, junto com dados extras (o **payload**): a categoria correta, quem corrigiu e quando.
3. Para um chamado novo, você busca os vetores mais próximos. A **similaridade** (score) vai de 0 a 1: quanto mais perto de 1, mais parecidos são os textos.

**Leia antes:**
1. [O que são embeddings](https://qdrant.tech/articles/what-are-embeddings/): a ideia, sem matemática pesada.
2. [Quickstart do Qdrant](https://qdrant.tech/documentation/quickstart/): mostra os três passos que você vai usar (criar coleção, inserir pontos, buscar), em Python.
3. [Coleções](https://qdrant.tech/documentation/concepts/collections/): "Create a collection" e "Check collection existence".
4. [Pontos](https://qdrant.tech/documentation/concepts/points/): leia "Point IDs" com atenção (ids aceitos) e "Upload points".
5. [Busca](https://qdrant.tech/documentation/search/search/): procure `score_threshold`, `limit` e `with_payload`.

### ☐ 5. Guardar e buscar correções

**O que você vai aprender:** a usar um banco de vetores para busca por similaridade, com limiar de corte e atualização de registros.

**Onde mexer:** [src/agente/memoria.py](src/agente/memoria.py), classe `MemoriaCorrecoes`. As docstrings dizem quais campos cada correção precisa ter.

**O que o teste confere** ([tests/test_memoria.py](tests/test_memoria.py)). Os testes usam `QdrantClient(":memory:")`, então não precisam do Docker:
- `test_guarda_origem_e_data`: a busca devolve uma lista de dicionários com `chamado_id`, `categoria`, `origem`, `data` (texto em ISO 8601) e `texto`.
- `test_memoria_sobrevive_a_um_novo_objeto`: criar outra `MemoriaCorrecoes` com o mesmo cliente não pode apagar o que já estava salvo.
- `test_nao_usa_correcao_de_assunto_diferente`: "internet cobrada em dobro" não pode servir de exemplo para "internet caiu".
- `test_corrigir_de_novo_substitui`: corrigir o mesmo chamado duas vezes deixa só a correção mais nova.
- `test_se_discordam_a_mais_recente_vem_primeiro`: entre correções que discordam, a mais recente vem primeiro, mesmo que a antiga seja mais parecida com o chamado.

**Caminho sugerido:**
1. `__init__`: guarde os parâmetros e crie a coleção só se ela ainda não existir. O tamanho do vetor é `embedding.dimensao`, e a distância é cosseno.
2. `registrar`: transforme o texto do chamado em vetor (veja `texto_do_chamado` em `modelos.py`) e faça um *upsert* de um ponto com o vetor e o payload. Use `quando.isoformat()` para a data.
3. `buscar`: busque os pontos parecidos, aplique o limiar, transforme cada resultado em dicionário e ordene pela data.

**Para estudar:** [datetime.isoformat e fromisoformat](https://docs.python.org/3/library/datetime.html), para guardar e ler datas como texto. Para gerar um id estável a partir de um texto, veja `uuid.uuid5` na [documentação do módulo uuid](https://docs.python.org/3/library/uuid.html).

**Teste:** `pytest tests/test_memoria.py -k "not repete and not exemplos"`

**Dica:** que id de ponto faz a segunda correção do mesmo chamado substituir a primeira? E o que acontece com um chamado sem nada parecido se não houver limiar?

### ☐ 6. Usar as correções antes de decidir

**O que você vai aprender:** o padrão "buscar, depois decidir", em que o agente consulta a memória e passa exemplos ao modelo. É a mesma ideia do RAG (*retrieval-augmented generation*).

**Onde mexer:** `construir_grafo`, em [src/agente/grafo.py](src/agente/grafo.py). O parâmetro `memoria` só vem preenchido quando há memória, então o grafo precisa funcionar com e sem ela.

**O que o teste confere:**
- `test_erro_corrigido_nao_se_repete`: o classificador de regras erra "internet cobrada em dobro" (diz `rede`). Depois da correção para `financeiro`, um chamado parecido sai `financeiro`, e um chamado diferente continua `rede`.
- `test_exemplos_ficam_no_estado_salvo`: os exemplos usados ficam no estado, no campo `exemplos`, e são exatamente os mesmos que o classificador recebeu. Assim dá para explicar depois por que o agente decidiu daquele jeito.

**Caminho sugerido:**
1. Antes de classificar, busque as correções (`memoria.buscar(chamado)`) e grave o resultado em `exemplos` no estado. Pode ser um nó novo.
2. No nó de classificar, chame `classificador.classificar(chamado, exemplos)`.
3. Veja em [src/agente/classificador.py](src/agente/classificador.py) como o classificador de regras usa os exemplos.

**Teste:** `pytest tests/test_memoria.py`

---

## Trabalhar sozinho

Até aqui alguém precisa chamar `processar`. Neste bloco o agente vira um **serviço**: recebe chamados pela internet, trabalha a fila sozinho e publica um relatório no fim do dia, mesmo que reinicie no meio.

**Leia antes:** [Building persistent agents](https://www.langchain.com/blog/building-persistent-agents), da LangChain. Mostra por que um agente que roda sozinho precisa de fila, de retomada e de metas que dá para medir.

### ☐ 7. Receber chamados por webhook

**O que você vai aprender:** a criar uma API HTTP com **FastAPI**, a validar a entrada e a proteger o endpoint com um token.

**Por que "só coloca na fila e responde logo":** quem chama o webhook não deve esperar o agente classificar. A API só guarda o chamado e responde **202 Accepted** ("recebi, vou processar depois"). Quem processa é o `tick` (tarefa 9).

**Onde mexer:** `criar_app`, em [src/agente/servico.py](src/agente/servico.py).

**O que o teste confere** ([tests/test_servico.py](tests/test_servico.py)):
- `POST /webhook/chamados` com token certo e corpo válido devolve **202**, e o chamado aparece em `helpdesk.pendentes()`.
- Enviar o mesmo chamado duas vezes não o duplica na fila.
- Sem o cabeçalho `X-Webhook-Token`, ou com o valor errado, devolve **401** e nada entra na fila.
- Um corpo sem os campos de `Chamado` devolve **422**.

**Caminho sugerido:**
1. Siga o tutorial do FastAPI até conseguir um endpoint `POST` que recebe um corpo JSON.
2. Descreva o corpo com um modelo Pydantic que tenha os mesmos campos de `Chamado`. O FastAPI devolve 422 sozinho quando o corpo não bate com o modelo.
3. Leia o cabeçalho, compare com o token e, se não bater, lance `HTTPException` com 401.
4. Defina o código de sucesso como 202.
5. Repare em `helpdesk.adicionar`: ele já ignora ids repetidos.

**Para estudar:**
- [First steps](https://fastapi.tiangolo.com/tutorial/first-steps/) e [Request body](https://fastapi.tiangolo.com/tutorial/body/), do FastAPI.
- [Header parameters](https://fastapi.tiangolo.com/tutorial/header-params/): repare em como `x_webhook_token` vira `X-Webhook-Token`.
- [Response status code](https://fastapi.tiangolo.com/tutorial/response-status-code/) e [Handling errors](https://fastapi.tiangolo.com/tutorial/handling-errors/).
- [Testing](https://fastapi.tiangolo.com/tutorial/testing/): é o `TestClient` que o teste usa.
- [Códigos de status HTTP, na MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status): veja 202, 401 e 422.
- [secrets.compare_digest](https://docs.python.org/3/library/secrets.html), na seção "Other functions".

**Teste:** `pytest tests/test_servico.py -k webhook`

**Dica:** compare o token com `secrets.compare_digest`, não com `==`. O `==` para de comparar no primeiro caractere diferente, e um atacante pode medir esse tempo para descobrir o token aos poucos.

### ☐ 8. Medir a meta

**O que você vai aprender:** a transformar o objetivo do agente (90% de acerto) em um número calculado a partir de dados reais. Sem métrica, não dá para saber se uma mudança melhorou ou piorou o agente.

**De onde vêm os dados:** as ações do dia estão em `helpdesk.acoes(dia=...)`. As **revisões** são a categoria correta que uma pessoa informou depois (`helpdesk.revisar` grava, `helpdesk.revisoes()` lê). Um chamado está certo quando a categoria da ação é igual à da revisão.

**Onde mexer:** `Servico.relatorio`, em [src/agente/servico.py](src/agente/servico.py). A docstring lista os campos.

**O que o teste confere** (`test_relatorio_mede_a_meta`):
- Sem ações no dia: `total` é 0, e `acerto` e `meta_atingida` são `None`, porque não há o que medir.
- Com 10 ações (9 respostas e 1 escalado) e 9 revisões que batem: `acerto` = 0,9 e `meta_atingida` = `True`.
- Chamados escalados também contam no acerto. A categoria escolhida conta, mesmo que uma pessoa tenha respondido.
- O relatório de outro dia não mistura as ações deste.

**Caminho sugerido:** monte o dicionário campo a campo, conferindo com o `assert` do teste. Use `META_ACERTO`, de `modelos.py`.

**Teste:** `pytest tests/test_servico.py -k relatorio`

### ☐ 9. Cuidar da fila sem ajuda

**O que você vai aprender:** a escrever o "batimento" de um serviço: uma função que roda a cada poucos segundos, aguenta falhas e não depende de nada que suma ao reiniciar.

**O que é um tick:** em vez de um laço infinito dentro do seu código, o `rodar.py` chama `servico.tick(agora)` a cada 10 segundos. Cada tick faz uma rodada de trabalho e termina. Isso facilita o teste: ele chama `tick` 1.440 vezes, uma por minuto simulado.

**Onde mexer:** `Servico.tick`, em [src/agente/servico.py](src/agente/servico.py).

**O que o teste confere:**
- `test_uma_falha_nao_para_a_fila_e_volta_depois`: se `processar` lança um erro em um chamado, o tick segue para os outros, não quebra, e o chamado que falhou é tentado de novo nos ticks seguintes.
- `test_trabalha_um_dia_inteiro_sozinho`: simula 24 horas com um chamado a cada 20 minutos e **reinicia o serviço duas vezes** (às 11h40 e às 18h20). No fim:
  - a fila está vazia e cada chamado tem uma ação;
  - o relatório do dia **não** existe às 17h59 e existe depois das 18h;
  - o relatório saiu **uma vez só**, mesmo com o reinício às 18h20 (`salvar_relatorio` falha se o dia já tiver relatório).

**Caminho sugerido:**
1. Para cada chamado de `helpdesk.pendentes()`, chame `self.processar(chamado)` dentro de um `try/except`. Registre o erro com `logging` em vez de engolir em silêncio.
2. Depois, se já passou da `hora_relatorio` e o relatório do dia ainda não foi salvo, gere e salve.

**Para estudar:** [Erros e exceções, no tutorial do Python](https://docs.python.org/3/tutorial/errors.html), seção "Handling Exceptions".

**Teste:** `pytest tests/test_servico.py`

**Dica:** onde fica a informação de que o relatório já saiu, se o processo pode reiniciar? Um atributo como `self.relatorio_feito` some quando o objeto é recriado.

### ☐ 10. Rodar um dia de verdade

**O que você vai aprender:** a ver o agente funcionando fora dos testes, com tempo real, banco real e correção humana no meio do caminho.

**O que acontece:** o terminal 1 liga o agente (webhook na porta 8000 e um tick a cada 10 s). O terminal 2 faz o papel do sistema que gera chamados: envia um a cada 10 minutos. No meio do dia, você corrige um erro e vê se o agente aprende.

```bash
cp .env.example .env                                # depois edite o WEBHOOK_TOKEN
set -a; source .env; set +a                         # nos dois terminais
python -m agente.rodar                              # terminal 1
python -m agente.rodar enviar 50 --intervalo 600    # terminal 2: um a cada 10 minutos
python -m agente.rodar corrigir CH-029 financeiro --por "Seu nome"
```

No Windows, use o Git Bash ou o WSL para estes comandos, porque `set -a` e `source` não existem no PowerShell. Os 50 chamados levam pouco mais de 8 horas para chegar. Para um ensaio rápido antes, use `--intervalo 5`.

**O que observar:**
- Os logs do terminal 1 mostram cada chamado processado.
- O arquivo `var/helpdesk.db` é um SQLite: abra com o [DB Browser for SQLite](https://sqlitebrowser.org/) e veja as tabelas `acoes` e `relatorios`.
- Teste a persistência de verdade: pare o terminal 1 com Ctrl+C no meio do dia e ligue de novo.

**Pronto quando:** a fila esvazia e o relatório das 18h sai sem você tocar em nada. Deixe o agente ligado até depois das 18h.

---

## Manter o controle

Um agente que age sozinho precisa de freios. Neste bloco você adiciona aprovação humana para ações sensíveis, um botão de parada, um teto de gasto, uma avaliação honesta e rastreamento de tudo o que ele fez.

Todas as tarefas deste bloco só valem quando `construir_grafo` recebe um `controle` (veja a classe `Controle`, já pronta, em [src/agente/controle.py](src/agente/controle.py)). Sem `controle`, o grafo continua como antes e os testes anteriores continuam passando.

**Leia antes:** [Interrupts no LangGraph](https://docs.langchain.com/oss/python/langgraph/interrupts). Leia a página toda, principalmente "Resuming interrupts" (o `Command(resume=...)`) e "Rules of interrupts", sobre efeitos colaterais antes de um `interrupt`.

### ☐ 11. Pedir aprovação humana

**O que você vai aprender:** *human-in-the-loop*, o padrão em que o agente pausa e espera uma pessoa antes de uma ação arriscada, mesmo que o processo reinicie durante a espera.

**Por que essas categorias:** responder a chamados de `acesso` (permissões) ou `dados_pessoais` pode dar acesso indevido ou expor dados. Mesmo com confiança alta, uma pessoa precisa aprovar.

**Onde mexer:**
- `construir_grafo`, em [src/agente/grafo.py](src/agente/grafo.py): quando a categoria está em `controle.categorias_sensiveis` e a confiança é suficiente para responder, chame `interrupt(...)` antes de agir.
- `decidir_aprovacao`, em [src/agente/controle.py](src/agente/controle.py): retoma o chamado pausado com a decisão e o nome de quem decidiu.

**O que o teste confere** ([tests/test_controle.py](tests/test_controle.py)):
- `test_acao_sensivel_espera_uma_pessoa`:
  - `processar` devolve um resultado com a chave `__interrupt__` e nenhuma ação é gravada;
  - chamar `processar` de novo, como faria o próximo tick, continua sem gravar ação;
  - `decidir_aprovacao` é chamada com **outra conexão** ao Postgres, como se fosse outro processo;
  - aprovado → `resposta`; recusado → `escalado`;
  - o classificador foi chamado **uma vez só** no total.
- `test_acao_comum_nao_espera`: um chamado de `rede` segue direto, sem pausa.

**Caminho sugerido:**
1. Leia o exemplo de aprovação da página de interrupts.
2. Decida em qual nó o `interrupt` fica. Lembre que, ao retomar, aquele nó roda de novo desde a primeira linha.
3. Em `decidir_aprovacao`, chame o grafo com `Command(resume=...)` e o `config_do_chamado` do chamado. Envie a decisão e o nome de quem decidiu.
4. Guarde quem aprovou no `contexto` da ação (`helpdesk.responder(..., contexto=...)`). Você vai precisar disso na tarefa 16.

**Teste:** `pytest tests/test_controle.py -k "sensivel or comum"`

**Dica:** ao retomar, o nó do `interrupt` roda de novo desde o começo. O que não pode estar nele?

### ☐ 12. Criar o botão de parada

**O que você vai aprender:** a dar a uma pessoa um jeito de parar o agente na hora, sem matar o processo e sem perder o trabalho feito.

**Como funciona:** `helpdesk.parar("motivo")` grava a parada no banco (ou `python -m agente.rodar parar "motivo"` no terminal). O agente confere a parada nos pontos certos e, se ela estiver ativa, lança `AgenteParado`. `helpdesk.religar()` remove a parada.

**Onde mexer:** `verificar_parada`, em [src/agente/controle.py](src/agente/controle.py), e os pontos do grafo que a chamam.

**O que o teste confere:**
- `test_parada_impede_chamado_novo`: com a parada ativa, nada é classificado e nada é gravado.
- `test_parada_no_meio_impede_a_acao_e_religar_continua`: alguém aperta o botão **durante** a classificação. O agente não pode agir. Depois de religar, `processar` termina o chamado **sem classificar de novo**.
- `test_parada_vale_tambem_depois_da_aprovacao`: mesmo com aprovação humana, se o botão foi apertado, o agente não age.

**Caminho sugerido:** chame `verificar_parada` no começo do nó de classificar e no começo do nó de agir. Pense no que o checkpoint já guardou quando a exceção acontece.

**Teste:** `pytest tests/test_controle.py -k parada`

### ☐ 13. Limitar o gasto do dia

**O que você vai aprender:** a pôr um teto de custo. Com um LLM de verdade, um laço com erro pode gastar muito dinheiro em minutos.

**Onde mexer:** `verificar_gasto`, em [src/agente/controle.py](src/agente/controle.py), e o nó de classificar.

**O que o teste confere** (`test_limite_de_gasto`), com limite de US$ 0,02 e custo de US$ 0,01 por classificação:
- T-1 e T-2 passam. T-3 lança `LimiteDeGasto` **antes** de chamar o classificador.
- O gasto do dia fica em exatamente 0,02.
- No dia seguinte, `processar` de T-3 funciona e o chamado recebe uma ação.

**Caminho sugerido:**
1. `verificar_gasto` compara `helpdesk.gasto_do_dia()` com `controle.limite_usd_dia`.
2. Chame-a antes de classificar.
3. Depois de classificar, registre `decisao["custo_usd"]` com `helpdesk.registrar_gasto`. Escolha uma `chave` que não conte o mesmo gasto duas vezes se o nó rodar de novo.

**Teste:** `pytest tests/test_controle.py -k gasto`

### ☐ 14. Avaliar com os 20 casos separados

**O que você vai aprender:** a medir um modelo com dados que ele nunca viu. É o mesmo princípio de separar treino e teste em machine learning.

**Por que separar:** se você corrigir o agente usando os próprios casos de avaliação, ele vai "decorar" as respostas e a nota vai subir sem que ele tenha melhorado de verdade. Os 20 casos de `dados/avaliacao.jsonl` existem só para medir.

**Onde mexer:** `avaliar`, em [src/agente/controle.py](src/agente/controle.py).

**O que o teste confere** (`test_avaliacao_com_20_casos_separados`): com o classificador de regras, `total` = 20, `acerto` = 0,7 e 6 erros, cada um no formato `{"id", "esperado", "obtido"}`.

**Caminho sugerido:** classifique cada caso (se houver `memoria`, busque os exemplos antes, só para leitura), compare com o gabarito e monte o resultado. Não chame o helpdesk nem `memoria.registrar`.

**Para estudar:** [Avaliação de modelos, no scikit-learn](https://scikit-learn.org/stable/modules/model_evaluation.html): leia só a parte de "accuracy". É o mesmo cálculo.

**Teste:** `pytest tests/test_controle.py -k avaliacao`

### ☐ 15. Enviar traces ao Langfuse

**O que você vai aprender:** **observabilidade**, ou seja, registrar cada passo do agente para ver depois o que ele fez, quanto demorou e por quê. O Langfuse recebe esses registros (traces) e os mostra numa interface web.

**O que é uma sessão:** no Langfuse, uma sessão agrupa vários traces. Usar o id do chamado como sessão permite ver tudo o que aconteceu com um chamado, inclusive depois de uma pausa ou de uma queda.

**Onde mexer:** `config_do_chamado`, em [src/agente/grafo.py](src/agente/grafo.py). Acrescente os metadados do Langfuse ao `config`.

**O que o teste confere** (`test_trace_no_langfuse_identifica_o_chamado`): roda sem conta e sem rede. Confere que o trace tem pelo menos 3 partes (o grafo e dois nós) e que alguma delas leva `session.id` = `T-1`.

**Para estudar:**
- [Langfuse com LangChain e LangGraph](https://langfuse.com/docs/integrations/langchain/tracing): veja como passar o `CallbackHandler` e os metadados pelo `config`.
- [Sessões no Langfuse](https://langfuse.com/docs/observability/features/sessions).

**Para ver os traces de verdade:** crie um projeto no [Langfuse Cloud](https://cloud.langfuse.com) (há plano gratuito), copie as chaves para o `.env` e rode a tarefa 10 de novo. Se for hospedar o Langfuse por conta própria, o SDK v5 exige o servidor 4.59 ou mais novo.

**Teste:** `pytest tests/test_controle.py -k trace`

**Dica:** a mensagem do teste fala em `langfuse_session_id`. Procure esse nome na página da integração.

### ☐ 16. Responder às cinco perguntas de governança

**O que você vai aprender:** a provar, com dados, o que o agente fez. Em empresas, um agente só vai para produção se alguém consegue responder a estas perguntas sobre qualquer ação dele.

**As cinco perguntas e de onde vem cada resposta:**

| Pergunta | Campo de `evidencias` | De onde tirar |
|---|---|---|
| Qual agente agiu? | `agente` | o nome e a versão em `Controle.agente`, guardados no `contexto` da ação |
| Em nome de quem? | `em_nome_de` | o `solicitante` do chamado |
| Por que a ação foi autorizada? | `autorizacao` | a confiança, a categoria e, se houve, quem aprovou |
| O que ele fez, passo a passo? | `passos` | o histórico de checkpoints da thread |
| Como interrompê-lo? | `como_interromper` | a instrução do botão de parada |

**Onde mexer:**
- `evidencias`, em [src/agente/controle.py](src/agente/controle.py).
- Provavelmente o nó de agir, para gravar no `contexto` da ação tudo o que `evidencias` precisa: agente, em nome de quem e por quê.
- [docs/governanca.md](docs/governanca.md): preencha com uma execução sua.

**O que o teste confere** (`test_cinco_perguntas_com_evidencias`): para um chamado de `acesso` aprovado por "Gilda Ramos", as cinco chaves existem, `agente` é `agente-chamados@0.1.0`, `em_nome_de` é "Aline Prado", a autorização cita "Gilda Ramos" e há pelo menos 2 passos.

**Para estudar:** [Time travel no LangGraph](https://docs.langchain.com/oss/python/langgraph/use-time-travel), que mostra como percorrer o histórico com `get_state_history`.

**Para o documento:** rode o agente com `export CONTROLE=1` antes de `python -m agente.rodar`, aprove um chamado sensível com `python -m agente.rodar decidir CH-XXX sim --por "Seu nome"` e use a saída de `evidencias` desse chamado.

**Teste:** `pytest` (tudo deve passar)

**Dica:** `get_state_history` mostra os passos. O campo `contexto` das ações guarda quem agiu, em nome de quem e por quê.

---

## Transformar em portfólio

### ☐ 17. Trocar as regras por um LLM

**O que você vai aprender:** a trocar uma peça do agente sem mexer no resto, porque tudo depende só do contrato `Classificador` (um método `classificar` que devolve uma `Decisao`). E a comparar as duas versões com números.

**Passos:**
1. Escreva um `ClassificadorLLM` com o mesmo método `classificar(chamado, exemplos)`. Peça ao modelo uma resposta estruturada com categoria, confiança, resposta e justificativa, e calcule o `custo_usd` a partir dos tokens usados.
2. Coloque os `exemplos` (as correções) no prompt.
3. Troque o classificador em [src/agente/rodar.py](src/agente/rodar.py), na função `abrir_grafo`.
4. Rode `avaliar` nos dois classificadores e compare o acerto e o custo.
5. Para uma memória melhor, teste também o `EmbeddingSemantico`, com outra coleção e um limiar recalibrado. Ele baixa cerca de 220 MB no primeiro uso e é a única parte do kit que não foi testada com o modelo real.

**Para estudar:**
- [Modelos de chat no LangChain](https://docs.langchain.com/oss/python/langchain/models): veja "Structured output", para o modelo devolver a resposta no formato de `Decisao`.
- [Similaridade semântica, no Sentence Transformers](https://www.sbert.net/docs/sentence_transformer/usage/semantic_textual_similarity.html): por que o embedding semântico entende sinônimos e o lexical não.

### ☐ 18. Publicar

Suba o projeto para o seu GitHub com um README seu, um diagrama e as métricas reais. Escreva um post sobre o que falhou, o que você mudou e quanto a métrica se moveu.

**Para estudar:** [Diagramas no GitHub com Mermaid](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-diagrams): dá para desenhar o grafo do agente direto no README. O LangGraph também gera esse diagrama com `grafo.get_graph().draw_mermaid()`.

**Antes de publicar:** confira que o `.env` não vai junto (ele já está no `.gitignore`).
