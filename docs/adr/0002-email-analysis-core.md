# ADR 0002 — Núcleo de análise local de e-mails (V0.7.0)

- **Status:** Integrado à main (V0.7.0); homologação funcional adiada para V1.0.0
- **Data:** 2027-01-01
- **Issue:** [#3 — Email classification and summarization core](https://github.com/Matheus-Sueth/SuethEmailIntelligence/issues/3)

## Contexto

A V0.6.1 entrega a importação EML/JSON, persistência MySQL, Redis/RQ, Scheduler e Ollama em seis containers. A próxima evolução deve transformar os e-mails importados em informação útil sem elevar significativamente o consumo da máquina, que executa localmente o modelo `qwen2.5-coder:3b`.

## Decisão proposta

Implementar uma análise consolidada por e-mail, com uma única chamada ao Ollama, executada de forma assíncrona pelo RQ. Não executar cinco chamadas especializadas nesta fase.

A análise retorna um objeto JSON validado contendo:

- `category`: `incident`, `project`, `request`, `informative`, `notification`, `administrative` ou `ambiguous`;
- `client_name`: nome explícito do cliente/empresa ou `null` quando não houver evidência;
- `needs_response`: booleano;
- `summary`: resumo conciso em português brasileiro.

A classificação é uma taxonomia inicial. Categorias deverão ser configuráveis em evolução futura. Não incluir prioridade, rascunhos, envio externo ou inferência de compromissos nesta entrega.

## Comportamento

1. Após importar um e-mail, o sistema registra a mensagem e agenda sua análise sem bloquear a resposta da importação.
2. Falha/indisponibilidade do Ollama não invalida a importação; o estado de análise permanece recuperável.
3. Resposta do modelo é validada por schema. JSON inválido não pode ser salvo como análise concluída.
4. Persistir resultado estruturado, modelo utilizado, versão do prompt e timestamps; evitar persistir chain-of-thought ou logs com corpo integral.
5. Reprocessamento deve ser idempotente por e-mail + modelo + versão do prompt, com possibilidade explícita de nova versão de prompt/modelo.
6. Processamento automático prioriza mensagens novas; histórico será processado em lote posteriormente, respeitando a fila histórica existente.

## Fora do escopo

- Outlook/MCP, Teams MCP e OpenAI.
- Criação de rascunhos e envio de respostas.
- Extração e análise de anexos.
- UI completa de dashboard/indicadores.
- Retenção granular e armazenamento opcional do corpo (roadmap faseado já aprovado).
- Benchmark conclusivo de qualidade; este ADR apenas define o pipeline a ser avaliado.

## Avaliação

A massa de avaliação planejada é de 100 e-mails, com 70 para desenvolvimento e 30 reservados para validação. Categorias da massa: 20 incidentes, 20 projetos, 20 solicitações, 15 informativos, 10 notificações, 10 administrativos e 5 ambíguos.

Metas preliminares — ainda não medidas:
- Categoria correta: >=85%.
- Cliente conhecido: >=90%.
- Necessidade de resposta: >=90%, reportando precisão e recall separadamente.
- Fidelidade do resumo: >=90%, mediante rubrica humana.
- Validade estrutural: 100%.
- Conteúdo enviado externamente sem política explícita: zero.

Registrar para cada benchmark a versão do código, modelo, prompt, massa, parâmetros, latência, uso de RAM/CPU, falhas e limitações.

## API e interface incluídas na evolução complementar\n\n- `GET /api/v1/emails` retorna listagem paginada (25 padrão, máximo 100), status e resultado mais recente, sem expor o corpo original.\n- `POST /api/v1/emails/{email_id}/analysis/retry` permite reprocessar apenas itens `FAILED`; demais estados retornam conflito.\n- A tela inicial apresenta tabela bilíngue com status, categoria, cliente, necessidade de resposta e resumo, com paginação e ação de reprocessamento.\n- Reprocessamento remove o job anterior da FailedJobRegistry antes de enfileirar novamente, mantendo chave idempotente.\n\n## Critérios de aceite técnicos

- Testes unitários com cliente Ollama mockado.
- Teste de integração worker → Ollama local → persistência.
- Teste de importação sem Ollama disponível, confirmando que a mensagem permanece importada e a análise pode ser reprocessada.
- Não duplicar análises para o mesmo e-mail/modelo/versão de prompt.
- Nenhum conteúdo de e-mail em logs de aplicação ou auditoria.
- CI oficial aprovada no HEAD final.
- Merge somente com autorização explícita para o SHA exato.
