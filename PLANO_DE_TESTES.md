# Plano de testes

## Testes executados

```text
src/domain/portfolio.test.ts: 4 testes
src/finance/returns.test.ts: 3 testes
src/finance/portfolio.test.ts: 2 testes
Total: 9 testes aprovados
```

## Cobertura atual

- Soma de percentuais igual a 100%.
- Percentuais negativos, não finitos e superiores a 100%.
- Identificadores repetidos.
- Retorno acumulado e anualizado conhecidos.
- Desempenho anual conhecido.
- Carteira sem rebalanceamento.
- Carteira com rebalanceamento anual.

## Validação do aplicativo

```bash
npm run test
npm run lint
npm run build
npm audit
```

## Pendências de teste

- Teste de navegador para interação do gráfico.
- Teste de CORS e disponibilidade do Yahoo Finance em ambiente real.
- Teste de RLS no Supabase.
- Teste de exportação em navegadores reais.

Os testes financeiros usam resultados matematicamente conhecidos e não dados de demonstração.
