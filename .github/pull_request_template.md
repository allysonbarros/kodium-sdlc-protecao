Demanda: <!-- ID no Kodium Control ou no sistema do cliente, ex.: KC-123 -->
Faixa: <!-- 1, 2 ou 3 -->
Estágio: <!-- intent | spec | plano | build | correção | incidente | infra -->
Origem: <!-- docs/plans/<slug>/plan.md (faixa 2 e 3), issue ou INC-... -->

## O que muda
<!-- Em duas ou três frases, para quem não viu a conversa. Cite os requisitos (R1, R2...). -->

## Alternativas descartadas
<!-- Lista curta, com o motivo de cada uma. -->

## Prova
<!-- Comandos rodados e a saída (suíte, lint, teste do requisito, eval se houver IA). -->

## Riscos e rollback
Rollback: <!-- obrigatório na faixa 3: como desfazer (revert, feature flag, migration reversa) -->

## Checklist do gate
- [ ] O diff bate com o plano (ou o plan.md foi atualizado neste PR)
- [ ] Testes existentes não tiveram asserção alterada para passar
- [ ] Sem dado pessoal em log, prompt externo ou fixture real
- [ ] Erro repetido da IA virou linha no CLAUDE.md neste PR (se houve)
- [ ] Quem aprova este PR não é quem o escreveu (pessoa ou agente)
