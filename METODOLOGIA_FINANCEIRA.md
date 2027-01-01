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
- O retorno total usa distribuições já incorporadas à série ou reinveste proventos de cobertura confirmada. A interface identifica as séries que medem variação de preço.
- A consulta individual mostra separadamente o retorno real, quando há IPCA, e o retorno na moeda de origem, quando disponível.

## Conversão cambial

Antes da exportação, o banco converte os valores para reais com a cotação da data de cada observação. Séries de preço médio mensal usam câmbio médio mensal. As séries para a simulação usam uma grade comum de fins de mês.

## Limitações

- Períodos sem observações mensais suficientes ficam indisponíveis para a simulação.
- Dados insuficientes geram erro explícito.
- Não há garantia de comparabilidade entre instrumentos de mercados diferentes.
- A aplicação não recomenda ativos ou apresenta o maior retorno como melhor investimento.
