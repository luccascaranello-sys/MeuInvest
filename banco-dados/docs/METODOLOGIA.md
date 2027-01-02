# Metodologia

- **Data-base** comum: último dia do mês anterior (`--data-base` muda). Âncora de N anos: mesma data N anos
  antes (fim de mês continua fim de mês). Usa a última cotação em ou antes da âncora, até 10 dias corridos.
- **Acumulada** = valor final com reinvestimento / valor inicial − 1. **Anualizada** = (1 + acumulada)^(1/N) − 1.
- **Total x preço**: "total" só quando a série já embute os rendimentos (por exemplo, índice) ou quando há cobertura de
  proventos para toda a janela. Senão "preco".
- **Proventos** reinvestidos no preço da data-ex; desdobramento, grupamento e bonificação entram como fator.
- **Salto sem evento** (razão > 1,8 ou < 0,55 em ações, ETFs, FIIs): o campo fica vazio, para não publicar um
  desdobramento não registrado como ganho ou perda.
- **Moedas do resultado**: original e BRL (PTAX venda nas mesmas datas). **Nominal** por padrão; `real_ipca`
  desconta o IPCA entre os meses das duas datas.
- **Câmbio**: reais por 1 unidade (PTAX venda), à vista, sem juros da moeda.
- **Petróleo**: Brent e WTI à vista em US$/barril (não é contrato futuro; sem armazenagem nem rolagem).
- **Ouro e prata**: média mensal em US$/onça troy; em reais, usa o câmbio médio do mês.
- **Cripto**: variação de preço sem staking nem forks. As datas das observações seguem UTC.
- **Renda fixa**: título individual só tem retorno se existiu na janela inteira e não venceu.
  CDI e Selic são índices de referência (`e_indice = 1`), não instrumentos.
  Cupons do Tesouro antes de jul/2012 não estão na fonte: janelas anteriores ficam como "preco".
- **FII**: retorno patrimonial (CVM, inclui distribuições) separado do retorno de mercado (B3).
- **Encerrados** ficam no banco (`ativo = 0`), nunca são apagados.
- **N-PORT** sai por trimestre, com atraso: na data-base padrão, fundos e ETFs dos EUA tendem a ficar vazios.
  Para eles, rode com data-base de dois trimestres atrás.

## Limitações conhecidas
- Valores brutos de IR, IOF, custódia e corretagem.
- Ações, ADRs e fundos fechados dos EUA são separados pelo nome do papel (heurística testada).
- Listas atuais (Nasdaq, HKEX) não trazem o que saiu de bolsa antes da primeira carga: há viés de sobrevivência
  nessas categorias. B3, CVM e ESMA trazem encerrados.

## Títulos federais alemães

O Deutsche Bundesbank publica o preço limpo de referência em Frankfurt, em euros
por 100 de valor nominal. Cada competência usa o último dia de negociação
da planilha até a data-base. O MeuInvest calcula a variação do preço limpo,
sem juros acumulados nem cupons. A série em reais usa a PTAX das datas das
observações. O cálculo cobre títulos nominais identificados por ISIN.

[Source: Deutsche Bundesbank](https://www.bundesbank.de/dynamic/action/en/service/federal-securities/prices-and-yields/810710/prices-and-yields-of-listed-federal-securities)

## Bitcoin e Ether

Para Bitcoin, o cálculo usa a mediana dos negócios BTC/USD do dia mais recente
entre os três últimos dias do mês em que há cinco negócios ou mais e a razão
entre o terceiro e o primeiro quartil do preço é de até 1,10. O preço reflete a
rede Bisq, em que negociações entre pares podem incluir um prêmio.

Para Ether, o cálculo usa a mediana dos últimos três a cinco negócios distintos
no pool WETH/USDC da Uniswap v3, nos 30 minutos antes do corte mensal. A
diferença entre o maior e o menor preço da amostra deve ser de até 3%.
O preço vem do estado do pool após cada negócio. Um USDC é tratado como
aproximação de um dólar, e o valor em reais é convertido pela PTAX.

- [Bisq Markets](https://markets.bisq.network/docs/api)
- [Uniswap v3, cálculo de preço do pool](https://blog.uniswap.org/uniswap-v3-math-primer)
- [dRPC, consulta aos eventos públicos da Ethereum](https://drpc.org/docs/ethereum-api/eventlogs/eth_getLogs)
- [AWS Public Blockchain Data, conferência de eventos](https://registry.opendata.aws/aws-public-blockchain/)

## Ações e REITs sul-coreanos

A série registra os preços de fechamento de negociações na Korea Exchange
em won sul-coreano, sem incluir distribuições. Prazos atravessados por saltos
que podem representar desdobramento ou grupamento sem registro de ajuste ficam
em branco. A conversão em reais usa um câmbio cruzado calculado pelo MeuInvest,
dividindo a taxa BRL por euro pela taxa KRW por euro, ambas do BCE no mesmo dia.

- [Financial Services Commission, cotações da KRX](https://www.data.go.kr/data/15094808/openapi.do)
- [cashlogy.kr, arquivo CSV da KRX](https://cashlogy.kr/en/korea-stock-data)
- [Korea Association of Real Estate Investment Trusts](https://www.kareit.or.kr/en/invest/page2.php)
- [Banco Central Europeu, taxas de referência](https://data.ecb.europa.eu/data/datasets/EXR)

## Valores unitários a partir do CDA

A CVM publica o valor de mercado e a quantidade das posições declaradas por fundos.
Para ações e ETFs brasileiros, a série usa o valor unitário em centavos quando a
posição reconcilia com esse valor e pelo menos três raízes de CNPJ concordam. O valor
escolhido precisa representar 80% ou mais das raízes presentes na amostra.

Para os ativos no exterior, o mesmo cadastro é combinado com a confirmação do ticker
e do mercado na bolsa ou no emissor. A série usa um valor unitário efetivamente
declarado em reais. A conciliação aceita variação de até 0,2% nas demais posições,
pois as contas dos fundos podem usar taxas de câmbio diferentes. Pelo menos duas
raízes precisam concordar ao centavo e, no mínimo, três precisam passar pela
conciliação. As séries estrangeiras do CDA apresentam variação em BRL.

Para fundos no exterior, a conciliação também exige concordância entre o código
do CDA, o nome do emissor, o país e o tipo Fundos Offshore. A rentabilidade mede
a variação patrimonial da classe por cota, em reais, sem adicionar distribuições.

[CVM, BB Global Fixed Income Fund — Classe I](https://sistemas.cvm.gov.br/docsrecebidos/20201028184938UPabc8aff7c43944418f55814d0bd1af55.pdf#page=13)

Os prazos exigem marcações concordantes em todas as competências entre as datas
de referência. A metodologia não soma dividendos e exclui prazos com saltos que
podem refletir desdobramentos ou grupamentos sem registro de ajuste.

- [CVM, Composição e Diversificação das Aplicações](https://dados.cvm.gov.br/dataset/fi-doc-cda)
- [Nasdaq, identificação das ações](https://www.nasdaq.com/market-activity/quotes/sec-filings)
- [State Street, SPY](https://www.ssga.com/us/en/individual/etfs/state-street-spdr-sp-500-etf-trust-spy)
- [Invesco, QQQ](https://www.invesco.com/us/en/financial-products/etfs/invesco-qqq-trust-series-1.html)
- [iShares, CSPX](https://www.ishares.com/uk/individual/en/products/253743/cspx)
- [iShares, IWDA](https://www.ishares.com/gls-download/literature/fact-sheet/swda-ishares-core-msci-world-ucits-etf-fund-fact-sheet-en-gb.pdf#page=3)
- [Vanguard, VWRA](https://www.vanguard.co.uk/professional/product/etf/equity/9679/ftse-all-world-ucits-etf-usd-accumulating)
