---
id: 2026-04-30-adotar-graphify-como-camada-opcional-para-projetos
date: 2026-04-30
title: Adotar Graphify como camada opcional para projetos consumidores
summary: Adotar Graphify como camada opcional para projetos consumidores
tags: []
task:
superseded_by: 2026-12-04-remove-graphify
---

**Decision:** Adotar Graphify como camada opcional para projetos consumidores

**Why:** Reduz tokens variáveis de exploração com contexto grafo-first, sem inflar prompt fixo do Spine

**Alternatives considered:** Tornar Graphify obrigatório (acoplamento indevido), manter somente leitura bruta de arquivos (maior custo por task)
