# Banco de ativos e rentabilidades

26 categorias (mesmos ids do front), Python 3.10+ **sem dependências externas**.

**Por que SQLite:** o app é estático no GitHub Pages; o banco é um arquivo, custa zero, roda no GitHub Actions e
gera JSON para o front. O SQL é portável para PostgreSQL/Supabase com poucos ajustes.

## Uso (dentro de `banco-dados/`)

```bash
python -m unittest                      # testes
python -m investdb atualizar            # carrega fontes, calcula, verifica, relata e exporta
python -m investdb carregar tesouro     # uma fonte só
python -m investdb calcular --data-base 2026-11-30
python -m investdb qualidade            # lacunas, saltos, valores inválidos
python -m investdb relatorio
python -m investdb exportar             # export/categorias.json e export/ativos/*.json
python -m investdb.site --atualizar     # carrega as fontes públicas e gera ../public/dados
python -m investdb.site --data-base 2026-11-30   # republica usando um banco existente
```

A primeira execução traz o histórico desde 2005; as seguintes, só o período recente (`--completo` refaz tudo).
Rodar de novo não duplica registros.

| Variável | Para |
|---|---|
| `SEC_USER_AGENT` | "Seu Nome email@dominio" (exigência da SEC) |
| `EIA_API_KEY` | chave gratuita da EIA |
| `WORLDBANK_XLSX_URL` | endereço atual de CMO-Historical-Data-Monthly.xlsx |
| `TIINGO_TOKEN` | só com licença: `carregar tiingo --confirmo-licenca` |

Cargas que dependem de arquivo seu:
```bash
python -m investdb carregar b3 --etfs etfs.csv              # coluna: ticker (ETFs confirmados)
python -m investdb carregar csv-cotacoes --arquivo c.csv    # chave|isin|ticker,data,valor
python -m investdb carregar csv-proventos --arquivo p.csv --cobertura-desde 2005-01-01 --cobertura-ate 2026-11-30
python -m investdb carregar espelhos                        # provisório, sem acesso às fontes oficiais
```

## GitHub Actions
`.github/workflows/deploy.yml` atualiza a base pública no dia 20 ou por execução manual com a opção de atualizar os dados.
O SQLite permanece no cache da execução. O deploy envia catálogos, séries e relatório filtrados por licença.

## Publicação para o app
`public/dados/manifesto.json` lista a data-base, a cobertura e as atribuições.
`public/dados/catalogo` contém as métricas por prazo, em frações. Os retornos em reais
têm a perspectiva da série, com preferência pela de mercado, e vêm acompanhados do
retorno real ou na moeda de origem quando calculáveis. `public/dados/series` oferece
séries mensais normalizadas para gráficos e simulações.

## Estado e pendências
- A carga da publicação inicial usou o Banco Central, a CVM, o Tesouro Transparente, o TreasuryDirect, o Banco Mundial e o espelho da EIA.
- As fontes com licença de redistribuição pendente permanecem fora da publicação.
- O catálogo do TreasuryDirect está disponível. O histórico do FedInvest requer verificação antes da publicação.
- Faltam: emissores soberanos fora dos EUA, Reino Unido e Suíça, bolsas do Japão, Índia, Canadá e Austrália,
  provedor de preços para Europa e outros mercados.
