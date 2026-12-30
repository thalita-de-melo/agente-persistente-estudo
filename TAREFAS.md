# Tarefas

Dez tarefas, em ordem, sobre um só agente. Cada uma acrescenta exigências sem desfazer as anteriores. Este guia supõe que você já conhece Python, Docker, bancos de dados e o básico de LangGraph. Ele não explica nada disso.

Uma tarefa está pronta quando os testes dela e os das anteriores passam **e** a ficha de conceito está preenchida por você. Troque ☐ por ☑ no que terminar.

| | Tarefa | Conceito |
|---|---|---|
| ☐ 1 | Retomar sem repetir | execução durável |
| ☐ 2 | Pagar uma vez em um banco que não ajuda | efeito ambíguo e conciliação |
| ☐ 3 | Esperar dias sem perder nada | esperas duráveis |
| ☐ 4 | Aprovações que envelhecem | decisão ligada ao contexto |
| ☐ 5 | Vários trabalhadores e um que acorda atrasado | lease e cerca (*fencing token*) |
| ☐ 6 | Fazer deploy com casos no meio do caminho | evolução com execuções em andamento |
| ☐ 7 | Viver muito sem ficar pesado | retenção de estado e trilha de auditoria |
| ☐ 8 | Aprender sem ser enganado | memória com procedência |
| ☐ 9 | Parar, limitar e desistir | controle de um agente sem fim natural |
| ☐ 10 | Um mês no pior mundo possível | verificação por invariantes |

## O projeto

O agente cuida de faturas de fornecedores fictícios. Um caso dura dias ou semanas: ele confere o valor, cobra uma correção, espera resposta, pede aprovação e paga no vencimento. O pagamento não tem volta.

| Arquivo | O que é |
|---|---|
| `src/agente/mundo.py` | Pronto. Banco, correio, pessoas e modelo, com defeitos de propósito. **Leia inteiro antes de começar.** |
| `src/agente/contratos.py` | Pronto. Tipos, prazos e limites. |
| `src/agente/agente.py` | Seu. Só os métodos públicos são fixos; tabelas, grafo e módulos são decisão sua. |
| `tests/` | O enunciado mais preciso. Os testes olham o que acontece no mundo, e não como você fez. |

Algumas decisões do ambiente:

- **O tempo é simulado.** Use sempre `self.relogio()` ou o equivalente que você criar, nunca `datetime.now()` nem `now()` no SQL. Um mês passa em segundos.
- **O modelo é um dublê.** Como um LLM, ele cobra por chamada e não se repete. Trocar por um de verdade é o último passo, e não o primeiro.
- **LangGraph é o ponto de partida, não uma obrigação.** Os testes aceitam qualquer desenho. Se você decidir não usá-lo em alguma parte, anote por quê.
- **Cuidado com a conexão.** O LangGraph grava checkpoints em outras threads. Não divida com o `PostgresSaver` a mesma conexão que o seu código usa.

```bash
python -m venv .venv && source .venv/bin/activate   # no Windows: .venv\Scripts\activate
pip install -e ".[dev]"
docker compose up -d
pytest tests/test_01_retomada.py -x                  # começa falhando com "Tarefa 1"
```

## O método

Marque os passos na linha **Método** de cada tarefa:

1. **Prever.** Escreva em 3 frases como você acha que funciona.
2. **Perguntar.** Peça à IA explicação, alternativas e trade-offs, ainda sem código.
3. **Construir.** Code à mão a parte central. Deixe para a IA a configuração e o código repetitivo.
4. **Quebrar.** Com os testes passando, provoque a falha sugerida e escreva a sua explicação antes de perguntar. Depois, desfaça a mudança.
5. **Explicar.** Sem consulta, diga em voz alta que problema isso resolve, quando não usar e como falha. Só então preencha a ficha.

Responda ao "Antes de codar" antes de abrir os testes da tarefa. Para a IA não entregar a solução, comece com este pedido:

```text
Conheço Python, Docker, bancos de dados e o básico de LangGraph. Estou estudando agentes
persistentes e vou codar a parte central à mão. Discuta o conceito abaixo com alternativas,
trade-offs e quando não usar. Critique o meu raciocínio e aponte uma sequência de eventos
que o quebre. Não escreva código nem diga como resolver a tarefa.

Conceito:
Como eu acho que funciona:
```

Em **Link do código**, na ficha, use o link permanente do GitHub: abra o arquivo, selecione as linhas e tecle `y`.

---

## ☐ 1. Retomar sem repetir

Você já usou um checkpointer. A questão aqui é outra: o que exatamente está salvo no instante em que o processo morre, e quem decide o que falta fazer quando outro processo assume.

**Método:** ☐ Prever · ☐ Perguntar · ☐ Construir · ☐ Quebrar · ☐ Explicar

### Antes de codar

1. **Prever, em 3 frases:** um processo morre entre receber a resposta do modelo e pagar a fatura. O que o próximo processo encontra gravado, e o que ele conclui disso?
   - Resposta:
2. O que é a unidade de retomada no seu desenho: o caso, o nó, a chamada externa? O que muda se ela for maior ou menor?
   - Resposta:
3. Quem sabe que um caso precisa de atenção agora: o checkpoint, uma tabela sua ou os dois? O que acontece se eles discordarem?
   - Resposta:
4. Que parte do trabalho você aceita repetir, e quanto isso custa?
   - Resposta:

**Perguntar à IA, ainda sem código:** checkpoint por passo (LangGraph), reexecução a partir de um histórico de eventos (Temporal) e uma máquina de estados sua em SQL: o que cada um exige do código e o que cada um garante.

| Codar à mão | Delegar à IA |
|---|---|
| O ciclo do `tick`, o desenho do estado, a decisão de retomada e a escolha do modo de durabilidade. | A abertura das conexões, o `CREATE TABLE` das tabelas que **você** desenhou e o `docker-compose.yml`. |

### Construir

- Implemente `__init__`, `abrir_caso`, `tick`, `estado` e `fechar`.
- Fatura com `valor` até `valor_pedido` é paga a partir do dia do vencimento, nunca antes. Nesta tarefa, os testes só usam faturas assim, de até 1.000.
- A resposta do modelo que já foi salva não é pedida de novo.
- A falha em um caso não atrapalha os outros.

**Testes:** `pytest tests/test_01_retomada.py`

**Para ler:** [Durability modes, em Checkpointers](https://docs.langchain.com/oss/python/langgraph/checkpointers); [Long-horizon agents and durable execution](https://martinfowler.com/articles/durable-execution-agents.html).

<details>
<summary>Uma pergunta para quando travar</summary>

No teste em que a fatura já chega vencida, quantas vezes o seu estado foi gravado antes do pagamento?

</details>

### Quebrar e explicar

**Quebrar:** troque o modo de durabilidade pelos outros dois, um por vez. Diga antes quais testes vão falhar. Se algum passar, explique que queda ele não está simulando.

- O que eu acho que vai acontecer:
- O que aconteceu e por quê:

**Ficha de conceito: execução durável**

| Campo | Sua resposta |
|---|---|
| Problema que resolve | |
| Sinais de uso | |
| Alternativa | |
| Falha típica | |
| Link do código | |

---

## ☐ 2. Pagar uma vez em um banco que não ajuda

`pagar` não aceita chave de idempotência. Quando a chamada não responde, o agente não sabe se o dinheiro saiu, e nenhum checkpoint resolve isso. O extrato existe, mas atrasa.

**Método:** ☐ Prever · ☐ Perguntar · ☐ Construir · ☐ Quebrar · ☐ Explicar

### Antes de codar

1. **Prever, em 3 frases:** o agente recebe `TempoEsgotado` ao pagar. Que sequência de passos leva a uma resposta segura, e quanto tempo ela leva?
   - Resposta:
2. Que informação precisa estar gravada **antes** da chamada para o próximo processo saber que houve uma tentativa?
   - Resposta:
3. O extrato veio vazio. Em que condições isso prova que o pagamento não aconteceu?
   - Resposta:
4. O que o agente deve fazer se o extrato também não responder por horas? Quem precisa saber?
   - Resposta:

**Perguntar à IA, ainda sem código:** chave de idempotência, *outbox* transacional, conciliação e saga: qual problema cada um resolve e por que os três primeiros não são a mesma coisa.

| Codar à mão | Delegar à IA |
|---|---|
| Tudo o que cerca a chamada a `pagar`: o que é gravado, quando, e a regra que autoriza uma nova tentativa. | Consultas SQL auxiliares para você inspecionar o banco depois de uma queda. |

### Construir

- Cada fatura tem no máximo um pagamento, com queda ou `TempoEsgotado` em qualquer ponto.
- O agente não desiste: se o pagamento não aconteceu, ele acaba acontecendo.
- Leia com atenção as docstrings de `pagar` e `consultar_pagamentos`: elas dizem o que o banco garante.
- Um teste mata o processo antes de comandos SQL espalhados pela vida do caso. Os pontos dependem do **seu** código.

**Testes:** `pytest tests/test_02_efeito_ambiguo.py`

**Para ler:** [Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-apis/); [Transactional outbox](https://microservices.io/patterns/data/transactional-outbox.html).

<details>
<summary>Uma pergunta para quando travar</summary>

Liste os estados possíveis de uma tentativa de pagamento do ponto de vista do agente. São mais de dois.

</details>

### Quebrar e explicar

**Quebrar:** faça o banco descumprir o contrato: em `consultar_pagamentos`, aumente o atraso do extrato para 30 minutos sem mudar a constante que o agente conhece. O que acontece no teste da queda depois de pagar? Que defesa ainda sobraria?

- O que eu acho que vai acontecer:
- O que aconteceu e por quê:

**Ficha de conceito: efeito ambíguo e conciliação**

| Campo | Sua resposta |
|---|---|
| Problema que resolve | |
| Sinais de uso | |
| Alternativa | |
| Falha típica | |
| Link do código | |

---

## ☐ 3. Esperar dias sem perder nada

Um caso passa quase toda a vida parado. Nesse tempo, prazos vencem com o agente desligado, e as mensagens chegam repetidas, fora de ordem ou no meio de outra coisa.

**Método:** ☐ Prever · ☐ Perguntar · ☐ Construir · ☐ Quebrar · ☐ Explicar

### Antes de codar

1. **Prever, em 3 frases:** o agente fica desligado do segundo ao nono dia, com um lembrete e uma escalada vencidos. O que ele faz no primeiro `tick` ao voltar?
   - Resposta:
2. Onde vive um prazo: em um processo que dorme, em uma linha do banco ou no estado do grafo? O que cada opção perde em uma queda?
   - Resposta:
3. Entre ler uma mensagem do correio e confirmá-la, onde você grava? O que cada ordem possível perde ou repete?
   - Resposta:
4. "Mais recente" é a última que chegou ou a última que foi enviada? Onde isso muda o resultado?
   - Resposta:

**Perguntar à IA, ainda sem código:** `interrupt`, agendador externo e linha com hora de acordar no banco: como cada um lida com prazo perdido e com evento que chega durante o processamento.

| Codar à mão | Delegar à IA |
|---|---|
| A modelagem de prazos e eventos, a ordem entre gravar e confirmar e a decisão do que fazer com prazos acumulados. | O texto das mensagens ao fornecedor e a conversão de datas e fusos. |

### Construir

- `valor` acima de `valor_pedido`: envie `pedido_correcao` e espere. Um valor corrigido até `valor_pedido` libera o pagamento. Se ainda estiver acima, envie `resposta` e volte a esperar.
- O silêncio conta a partir da última mensagem trocada com o fornecedor, sem contar o lembrete. Com 3 dias, envie um `lembrete`. Com 7, abra uma tarefa `escalado` e encerre o caso.
- Se os dois prazos venceram juntos, só escale.
- Vale o valor da mensagem com o maior `enviada_em`. Cada mensagem é lida pelo modelo uma vez.
- Mensagem de caso encerrado ou desconhecido é confirmada e não muda nada.

**Testes:** `pytest tests/test_03_esperas.py`

**Para ler:** [Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts); [Idempotent consumer](https://microservices.io/patterns/communication-style/idempotent-consumer.html).

<details>
<summary>Uma pergunta para quando travar</summary>

No teste em que a resposta chega antes de o agente começar a esperar, em que momento ele decide quando vai acordar? E o que ele já tinha lido até ali?

</details>

### Quebrar e explicar

**Quebrar:** derrube o agente logo depois de `enviar` e só o religue 25 horas depois. Quantos pedidos o fornecedor recebe? Dá para garantir um só? Escreva qual lado do dilema você escolheu.

- O que eu acho que vai acontecer:
- O que aconteceu e por quê:

**Ficha de conceito: esperas duráveis**

| Campo | Sua resposta |
|---|---|
| Problema que resolve | |
| Sinais de uso | |
| Alternativa | |
| Falha típica | |
| Link do código | |

---

## ☐ 4. Aprovações que envelhecem

Pausar e retomar com uma pessoa você já conhece. O difícil é o intervalo: ela aprova o que viu, e o caso pode ter mudado antes, durante ou depois da decisão.

**Método:** ☐ Prever · ☐ Perguntar · ☐ Construir · ☐ Quebrar · ☐ Explicar

### Antes de codar

1. **Prever, em 3 frases:** a pessoa aprova um pagamento de 2.000, e uma mensagem com outro valor chega antes do vencimento. Em que momento o agente percebe, e o que acontece com a aprovação?
   - Resposta:
2. O que identifica uma aprovação: o caso, o valor ou o pedido que a pessoa viu?
   - Resposta:
3. Se o valor muda e depois volta ao original, a aprovação antiga vale? Defenda a sua posição e compare com a regra da tarefa.
   - Resposta:
4. Ao acordar com um pagamento devido e uma mensagem não lida, qual vem primeiro? Por quê?
   - Resposta:

**Perguntar à IA, ainda sem código:** aprovar uma ação exata, aprovar um limite e aprovar uma política: o que cada forma deixa passar quando o contexto muda.

| Codar à mão | Delegar à IA |
|---|---|
| O vínculo entre a decisão e o que foi mostrado, a invalidação e as respostas de `decidir`. | Um script de terminal que lista as tarefas abertas e chama `decidir`. |

### Construir

- Pagamento acima de 1.000 precisa de aprovação. Abra `aprovar_pagamento` com `valor` e `conta` no `resumo`.
- `decidir` pode ser chamado de outro processo. Ele só registra; quem age é o `tick`.
- Mudou o que a pessoa viu? A aprovação cai, já dada ou não, e o agente pede outra com uma chave nova, mesmo que o valor volte ao anterior.
- Respostas de `decidir`: `aceita`; `repetida`, quando a mesma decisão já foi tomada; `conflito`, quando já há uma decisão contrária, e a primeira continua valendo; `vencida`, quando o pedido perdeu a validade.
- Recusa escala o caso. Aprovação não antecipa o vencimento.

**Testes:** `pytest tests/test_04_aprovacao.py`

**Para ler:** [Rules of interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts); [Durable is not the same as correct, no artigo sobre agentes de longa duração](https://martinfowler.com/articles/durable-execution-agents.html).

<details>
<summary>Uma pergunta para quando travar</summary>

Se você retoma um `interrupt` com um simples "sim", como o grafo sabe a que pergunta esse "sim" responde?

</details>

### Quebrar e explicar

**Quebrar:** com um gancho em `("antes", "pagar")`, faça chegar uma mensagem com outro valor nesse instante. O agente paga? Dá para fechar essa janela ou só diminuí-la?

- O que eu acho que vai acontecer:
- O que aconteceu e por quê:

**Ficha de conceito: decisão ligada ao contexto**

| Campo | Sua resposta |
|---|---|
| Problema que resolve | |
| Sinais de uso | |
| Alternativa | |
| Falha típica | |
| Link do código | |

---

## ☐ 5. Vários trabalhadores e um que acorda atrasado

Com mais de um processo, alguém precisa ser o dono do caso. E um dono pode parar por minutos no pior instante e voltar achando que nada mudou.

**Método:** ☐ Prever · ☐ Perguntar · ☐ Construir · ☐ Quebrar · ☐ Explicar

### Antes de codar

1. **Prever, em 3 frases:** o trabalhador A para logo antes de `pagar`, B assume o caso e paga. A volta. O que impede o segundo pagamento?
   - Resposta:
2. Uma trava com prazo garante que só um trabalhador age? Encontre a sequência em que ela não garante.
   - Resposta:
3. Quem está em posição de recusar o atrasado: ele mesmo, o seu banco ou o banco que recebe o pagamento?
   - Resposta:
4. O que A pode estragar no **seu** banco ao voltar, mesmo sem pagar nada?
   - Resposta:

**Perguntar à IA, ainda sem código:** trava presa à conexão, `SKIP LOCKED`, lease com prazo e cerca: o que cada um protege quando um processo pausa, e não morre.

| Codar à mão | Delegar à IA |
|---|---|
| A tomada do caso, a renovação ou perda da posse, a cerca e a proteção das gravações feitas por quem perdeu o caso. | Um gerador de carga com vários processos, para você observar a disputa. |

### Construir

- Vários `Agente` usam o mesmo banco ao mesmo tempo, sem trabalho repetido.
- O caso de quem morreu volta para a fila depois de `config.lease`.
- B não pode ficar bloqueado esperando A. Nos testes, esperar mais de 5 s por uma trava do Postgres vira erro.
- O atrasado não paga e não grava por cima do que B fez.
- Isso muda a sua tarefa 2? Releia a docstring de `consultar_pagamentos` sobre a `cerca`.

**Testes:** `pytest tests/test_05_concorrencia.py`

**Para ler:** [How to do distributed locking, de Martin Kleppmann](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html); [SELECT ... FOR UPDATE SKIP LOCKED](https://www.postgresql.org/docs/current/sql-select.html).

<details>
<summary>Uma pergunta para quando travar</summary>

Uma cerca só protege depois que alguém com um número maior a mostrou a quem recebe a chamada. Quando B faz isso?

</details>

### Quebrar e explicar

**Quebrar:** chame o banco sem `cerca` e rode os testes. Depois, devolva a cerca e reduza `config.lease` para um segundo, com chamadas lentas ao modelo. O que piora, e o que continua correto?

- O que eu acho que vai acontecer:
- O que aconteceu e por quê:

**Ficha de conceito: lease e cerca (*fencing token*)**

| Campo | Sua resposta |
|---|---|
| Problema que resolve | |
| Sinais de uso | |
| Alternativa | |
| Falha típica | |
| Link do código | |

---

## ☐ 6. Fazer deploy com casos no meio do caminho

Um agente que vive semanas é mais velho que o seu código. A regra muda, o grafo muda, e os casos abertos continuam lá, com o estado que a versão anterior gravou.

**Método:** ☐ Prever · ☐ Perguntar · ☐ Construir · ☐ Quebrar · ☐ Explicar

### Antes de codar

1. **Prever, em 3 frases:** você publica a versão 2 enquanto 30 casos da versão 1 esperam aprovação. O que cada um deles deve encontrar ao acordar?
   - Resposta:
2. Que mudanças no grafo ou no estado quebram um caso parado, e quais só mudam o comportamento dele em silêncio?
   - Resposta:
3. Quando é certo migrar um caso antigo para a regra nova, e quando isso é uma injustiça ou um risco?
   - Resposta:
4. O deploy volta atrás. O que a versão antiga faz com um caso que ela não entende?
   - Resposta:

**Perguntar à IA, ainda sem código:** versão gravada no caso, ramificação no código (*patching*) e processos separados por versão: quando dá para apagar o código antigo em cada opção.

| Codar à mão | Delegar à IA |
|---|---|
| Onde a versão é gravada, como o código escolhe a regra e o que o trabalhador antigo ignora. | Uma consulta que mostre quantos casos abertos restam por versão. |

### Construir

- O caso guarda a versão do `Agente` que o abriu e termina com a regra dela.
- Versão 2: acima de 1.000, são duas pessoas diferentes. A mesma pessoa de novo é `repetida`. Uma recusa basta para escalar.
- Um trabalhador só cuida de casos de versão igual ou menor que a dele.

**Testes:** `pytest tests/test_06_versoes.py`

**Para ler:** [Backward compatibility, no LangGraph](https://docs.langchain.com/oss/python/langgraph/backward-compatibility); [Versioning, no Temporal](https://docs.temporal.io/develop/python/workflows/versioning).

<details>
<summary>Uma pergunta para quando travar</summary>

O teste não mexe no formato do seu estado. O que aconteceria hoje com um checkpoint antigo se você acrescentasse um campo obrigatório?

</details>

### Quebrar e explicar

**Quebrar:** em um branch separado, pare um caso no meio, renomeie o nó ou o campo de estado de que ele depende e religue o agente. A falha é barulhenta ou silenciosa? Escreva o roteiro para fazer essa mudança sem perder o caso.

- O que eu acho que vai acontecer:
- O que aconteceu e por quê:

**Ficha de conceito: evolução com execuções em andamento**

| Campo | Sua resposta |
|---|---|
| Problema que resolve | |
| Sinais de uso | |
| Alternativa | |
| Falha típica | |
| Link do código | |

---

## ☐ 7. Viver muito sem ficar pesado

Trezentas mensagens em um caso. Guardar tudo faz o banco e o contexto do modelo crescerem sem parar. Apagar tudo leva embora a explicação do que foi feito.

**Método:** ☐ Prever · ☐ Perguntar · ☐ Construir · ☐ Quebrar · ☐ Explicar

### Antes de codar

1. **Prever, em 3 frases:** se a lista de mensagens fica no estado e há um checkpoint por passo, como o espaço cresce de 100 para 300 mensagens? Dê um número.
   - Resposta:
2. Separe o que o agente precisa para **continuar** do que alguém precisa para **entender** o caso. Que dados estão nos dois grupos?
   - Resposta:
3. Que checkpoints antigos você ainda usaria, e para quê?
   - Resposta:
4. O que um resumo feito por um modelo pode perder que uma auditoria não perdoa?
   - Resposta:

**Perguntar à IA, ainda sem código:** podar checkpoints, guardar só diferenças (`DeltaChannel`), resumir a conversa e extrair campos: custo, risco e o que cada um impede depois.

| Codar à mão | Delegar à IA |
|---|---|
| A política de retenção, o que entra no estado e o que vai para o `historico`. | Um gráfico de bytes por mensagem, a partir das medições que você fizer. |

### Construir

- Depois das primeiras 100, cada mensagem pode deixar no máximo 400 bytes no seu banco, somando todas as tabelas.
- O modelo recusa mais de 4.000 caracteres por chamada.
- Implemente `historico`. Ele resiste à poda, sai em ordem e não repete um passo que foi refeito depois de uma queda.
- Use os tipos `pedido_correcao`, `lembrete`, `resposta`, `escalado` e `pagamento` para esses passos. Os outros são seus.

**Testes:** `pytest tests/test_07_crescimento.py`

**Para ler:** [Delta Channels: how we're evolving our runtime](https://www.langchain.com/blog/delta-channels-evolving-agent-runtime); [Checkpointers](https://docs.langchain.com/oss/python/langgraph/checkpointers).

<details>
<summary>Uma pergunta para quando travar</summary>

Meça antes de mudar: que tabela cresce mais, e quantas cópias do mesmo dado há nela?

</details>

### Quebrar e explicar

**Quebrar:** desligue a poda e meça os bytes com 50, 100, 200 e 400 mensagens. O crescimento é linear ou quadrático? Compare com o seu palpite e explique a diferença.

- O que eu acho que vai acontecer:
- O que aconteceu e por quê:

**Ficha de conceito: retenção de estado e trilha de auditoria**

| Campo | Sua resposta |
|---|---|
| Problema que resolve | |
| Sinais de uso | |
| Alternativa | |
| Falha típica | |
| Link do código | |

---

## ☐ 8. Aprender sem ser enganado

Uma mensagem em um caso pode mudar o destino do dinheiro em todos os próximos. Memória de longo prazo é também uma porta de entrada, e apagar um dado significa apagar todas as cópias.

**Método:** ☐ Prever · ☐ Perguntar · ☐ Construir · ☐ Quebrar · ☐ Explicar

### Antes de codar

1. **Prever, em 3 frases:** chega uma mensagem com uma conta nova. O que muda para este caso, para os outros abertos e para os futuros, antes e depois de alguém confirmar?
   - Resposta:
2. Que perguntas você precisa conseguir responder sobre um fato guardado antes de deixar o agente agir com base nele?
   - Resposta:
3. Dois fatos se contradizem. Você apaga o antigo, marca como revogado ou guarda os dois? O que cada escolha custa na leitura?
   - Resposta:
4. Liste todos os lugares em que o e-mail de uma pessoa pode estar no seu banco. Quantos você lembrou sem olhar?
   - Resposta:

**Perguntar à IA, ainda sem código:** memória vetorial, fatos com período de validade e perfil único que é sobrescrito: como cada um trata contradição, revogação e esquecimento.

| Codar à mão | Delegar à IA |
|---|---|
| O modelo do fato, a regra de validade, o efeito nos casos abertos e o alcance de `esquecer`. | A consulta que procura um texto em todas as colunas e a geração de mensagens enganosas para testar. |

### Construir

- Mensagem com conta nova abre `confirmar_conta`, com `conta` no `resumo`. Uma pessoa basta, em qualquer versão, e `decidir` aceita mesmo que o caso de origem já tenha terminado.
- Enquanto houver uma troca sem decisão, nenhum pagamento sai para o fornecedor. A espera não escala o caso.
- Confirmada, a conta vale para todos os casos abertos e futuros do fornecedor, mesmo que a fatura traga a antiga. Entre duas confirmadas, vale a de maior `enviada_em`.
- Trocar a conta derruba a aprovação de pagamento, como na tarefa 4.
- `esquecer` apaga o contato e o conteúdo das mensagens em todo o banco do agente. Mensagens atrasadas não trazem nada de volta. O pagamento continua no `historico`.

**Testes:** `pytest tests/test_08_memoria.py`

**Para ler:** [MemoryGraft: persistent compromise of LLM agents](https://arxiv.org/html/2512.16962); [Revoked but still authoritative](https://arxiv.org/pdf/2609.08258); [Defending agent memory from poisoning, da Zep](https://blog.getzep.com/defending-agent-memory-poisoning/).

<details>
<summary>Uma pergunta para quando travar</summary>

O teste de `esquecer` procura o texto também dentro de colunas binárias. O que há nelas?

</details>

### Quebrar e explicar

**Quebrar:** escreva a mensagem de fraude mais convincente que puder, com um `remetente` estranho. Olhe só o `resumo` da tarefa `confirmar_conta`: a pessoa conseguiria perceber? O que você acrescentaria?

- O que eu acho que vai acontecer:
- O que aconteceu e por quê:

**Ficha de conceito: memória com procedência**

| Campo | Sua resposta |
|---|---|
| Problema que resolve | |
| Sinais de uso | |
| Alternativa | |
| Falha típica | |
| Link do código | |

---

## ☐ 9. Parar, limitar e desistir

Um script com defeito termina. Um agente persistente com defeito continua: tenta de novo, gasta de novo, responde a outro robô. Os freios também precisam sobreviver a reinícios.

**Método:** ☐ Prever · ☐ Perguntar · ☐ Construir · ☐ Quebrar · ☐ Explicar

### Antes de codar

1. **Prever, em 3 frases:** alguém aperta o botão de parada enquanto o modelo responde. O que acontece com a resposta, com os outros trabalhadores e com os prazos que vencem durante a parada?
   - Resposta:
2. Três trabalhadores conferem o gasto ao mesmo tempo, e todos veem folga para mais uma chamada. Quanto você gasta?
   - Resposta:
3. Um contador de tentativas na memória e um processo que reinicia a cada falha: quantas tentativas acontecem?
   - Resposta:
4. Como o agente percebe que está ocupado, mas não está avançando?
   - Resposta:

**Perguntar à IA, ainda sem código:** *retry* do framework, fila de casos sem solução e *circuit breaker*: que falhas cada um trata e o que sobrevive a um reinício.

| Codar à mão | Delegar à IA |
|---|---|
| Os pontos de verificação da parada, a contagem do gasto entre processos, a contagem de tentativas e o critério de desistência. | A fórmula de espera crescente com variação aleatória, que você confere à mão com três valores. |

### Construir

- Depois de `parar`, nenhum trabalhador começa outra chamada ao modelo nem outro efeito. O que o modelo já respondeu não se perde. `religar` continua de onde parou.
- O gasto do dia, somando todos os trabalhadores, não passa de `config.limite_usd_dia`. Cada chamada custa `CUSTO_USD`, mesmo se falhar. Quem ficou sem verba volta no dia seguinte (UTC).
- No máximo `config.max_tentativas` tentativas seguidas com falha, com espera crescente. Depois, escale. Um pagamento que ninguém sabe se saiu não pode ser escalado antes da conciliação.
- No máximo `config.max_mensagens` mensagens ao fornecedor por caso. Se a conversa não avançar, escale.

**Testes:** `pytest tests/test_09_controle.py`

**Para ler:** [Fault tolerance](https://docs.langchain.com/oss/python/langgraph/fault-tolerance); [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter).

<details>
<summary>Uma pergunta para quando travar</summary>

Conferir e depois gastar são dois passos. O que cabe entre eles?

</details>

### Quebrar e explicar

**Quebrar:** com um gancho em `("antes", "pagar")`, aperte o botão nesse instante. O pagamento sai? Escreva em uma frase o que o seu botão promete e o que ele não promete.

- O que eu acho que vai acontecer:
- O que aconteceu e por quê:

**Ficha de conceito: controle de um agente sem fim natural**

| Campo | Sua resposta |
|---|---|
| Problema que resolve | |
| Sinais de uso | |
| Alternativa | |
| Falha típica | |
| Link do código | |

---

## ☐ 10. Um mês no pior mundo possível

Até aqui, cada teste escolheu a falha. Agora elas são sorteadas e se combinam: quarenta faturas, três trabalhadores, quedas, duplicatas, dois dias fora do ar e um deploy.

**Método:** ☐ Prever · ☐ Perguntar · ☐ Construir · ☐ Quebrar · ☐ Explicar

### Antes de codar

1. **Prever, em 3 frases:** qual das suas nove tarefas vai falhar primeiro neste teste, e em que combinação de eventos?
   - Resposta:
2. Que frases sobre o sistema precisam ser verdade em qualquer instante? E quais só precisam ser verdade no fim?
   - Resposta:
3. Que falhas reais este simulador não produz?
   - Resposta:
4. Um teste com sorteio falhou uma vez em cem. O que você precisa ter guardado para investigar?
   - Resposta:

**Perguntar à IA, ainda sem código:** teste por propriedades, simulação determinística e injeção de falhas em produção: que tipo de defeito cada um encontra.

| Codar à mão | Delegar à IA |
|---|---|
| A investigação de cada falha, pelo `historico` e pelo banco, e duas invariantes suas. | Um relatório por semente e a execução de muitas sementes em paralelo. |

### Construir

- Os testes das tarefas 1 a 9 continuam passando.
- Rode ao menos 20 sementes, por exemplo `SEMENTES=1,2,3 pytest tests/test_10_um_mes.py`.
- Acrescente duas invariantes suas em `invariantes`.
- Os trabalhadores rodam em turnos, para a mesma semente sortear parecido. Identificadores e frases do modelo ainda variam.

**Testes:** `pytest tests/test_10_um_mes.py`

**Para ler:** [Explicit locking, no Postgres](https://www.postgresql.org/docs/current/explicit-locking.html); [Durable is not the same as correct](https://martinfowler.com/articles/durable-execution-agents.html).

### Quebrar e explicar

**Quebrar:** sabote o seu agente de propósito, tirando uma proteção por vez. Alguma sabotagem passa por todas as sementes? Se passar, falta uma invariante ou falta um tipo de falha no simulador?

- O que eu acho que vai acontecer:
- O que aconteceu e por quê:

**Ficha de conceito: verificação por invariantes**

| Campo | Sua resposta |
|---|---|
| Problema que resolve | |
| Sinais de uso | |
| Alternativa | |
| Falha típica | |
| Link do código | |

---

## Depois das dez

Escolha um caminho, com o mesmo método:

- **Modelo de verdade.** Escreva uma classe com os métodos de `Modelo`, usando um LLM. Que testes deixam de fazer sentido, e o que você põe no lugar deles?
- **Outro motor.** Refaça as tarefas 1 a 3 com Temporal ou DBOS. O que some do seu código, e o que continua sendo problema seu?
- **Escrever sobre isso.** Conte a falha mais difícil que você encontrou, como a reproduziu e que invariante a pega hoje.
