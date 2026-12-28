# Metodologia financeira

## Retorno individual

- Retorno acumulado: valor final / valor inicial - 1.
- Retorno anualizado: `(valor final / valor inicial)^(1/anos) - 1`.
- Retorno anual: valor de fim de ano / valor de fim do ano anterior - 1.
- Anos positivos e negativos são contados a partir dos retornos anuais disponíveis.

## Carteira sem rebalanceamento

Cada ativo começa com o peso definido pelo usuário. O valor de cada posição cresce pelo retorno do ativo; os pesos mudam naturalmente.

## Carteira com rebalanceamento anual

Ao iniciar cada novo ano observado, o valor total é redistribuído aos pesos originais. A evolução usa os retornos mensais disponíveis.

## Dados não presumidos

- Custos de negociação não são presumidos.
- Impostos não são presumidos.
- Distribuições são usadas apenas quando o preço ajustado da origem as incorpora.
- Conversão cambial não é aplicada automaticamente.
- Inflação não é aplicada automaticamente.

## Conversão cambial

O módulo `finance/currency.ts` converte uma série por uma série de taxa cambial alinhada por data. O usuário deve fornecer a taxa correta; a aplicação não cria taxas fictícias.

## Limitações

- Séries com datas diferentes são alinhadas pela data mais próxima.
- Dados insuficientes geram erro explícito.
- Não há garantia de comparabilidade entre instrumentos de mercados diferentes.
- A aplicação não recomenda ativos ou apresenta o maior retorno como melhor investimento.
