# Ciclo de Entrega (Enxuto)

## Objetivo
Executar tarefas com previsibilidade e qualidade, mantendo documentação mínima e útil.

## Ciclo Padrão
1. **Intake da tarefa**
   - Definir objetivo, escopo e critério de aceite.
2. **Plano rápido**
   - Definir abordagem em poucas linhas.
   - Definir plano de testes (positivo, negativo, regressão).
3. **Execução em `feature/*`**
   - Implementar o mínimo necessário para entregar valor.
4. **Validação**
   - Executar testes definidos.
   - Validar impacto em áreas relacionadas.
5. **Registro (harvest)**
   - Criar a entrada da entrega em `docs/memory/ledger/deliveries/` (frontmatter com `tags:` e `summary:`) e atualizar o Current state em `docs/memory/ledger/progress.md`.
   - Registrar recorrências em `docs/memory/ledger/learnings/` (um arquivo por `LEARN-NNN`) quando houver incidente ou retrabalho.
   - Registrar decisões como entradas em `docs/memory/ledger/decisions/`.
   - Fechar a task: `python3 .spine/scripts/spine.py task close <arquivo>` marca `status: DONE`, move o arquivo para `completed_tasks/`, escreve o esqueleto da entrega, atualiza o Idea Bank e regenera os índices.
   - Entregar: `python3 .spine/scripts/spine.py task ship <arquivo> -m "<tipo>: <assunto>"` faz o commit e o merge em `develop`; nunca faz push.
6. **Promoção**
   - `feature/*` -> `develop` -> `staging` -> `production` -> `main`.

## Definição de Pronto
- Critério de aceite atendido.
- Testes previstos executados.
- Memory-bank atualizado.
- Sem pendência crítica não documentada.

## Guard Rail Anti-Overengineering
- Não criar abstração nova sem 2 casos reais.
- Não adicionar ferramenta nova sem substituir algo ou reduzir custo/tempo.
- Priorizar solução simples antes de solução “genérica”.
