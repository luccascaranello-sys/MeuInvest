# Mapa de fontes (levantado em 29/12/2026)

"Conferido" = termos ou formato lidos nesta data. "Não conferido" = conhecimento prévio ou página não acessada:
verifique antes de publicar. Nada aqui é parecer jurídico sobre licenças.

## Fontes

| Fonte | Cobertura | Histórico | Custo | Limites de acesso | Pode exibir no app? |
|---|---|---|---|---|---|
| BCB PTAX | Moedas | Diário, mais de 20 anos | Grátis | Sem chave | Sim, citando a fonte (ODbL). Conferido |
| BCB SGS | CDI (12), Selic (11), IPCA (433) | Décadas | Grátis | 10 anos por consulta em série diária | Sim, citando (ODbL). Conferido |
| Tesouro Transparente | PU diário e cupons pagos | PU desde dez/2004; cupons desde jul/2012 | Grátis | Sem chave | ODbL, com atribuição ao Tesouro Nacional |
| CVM Dados Abertos | Fundos, FII, ofertas | Fundos desde 2000; FII desde 2016 | Grátis | ZIPs mensais/anuais | Sim, citando (ODbL). Conferido |
| CVM CDA | Valores unitários de ações, ETFs e cotas de fundos conciliados entre carteiras declaradas | Arquivos desde 2005, com cobertura variável por ativo | Grátis | ZIP mensal ou anual, exclui posições confidenciais | Sim, citando (ODbL). Conferido |
| Financial Services Commission / KRX | Fechamentos de ações e REITs coreanos | Desde 2020 ou desde a listagem | Grátis | CSVs por papel em [cashlogy.kr](https://cashlogy.kr/en/korea-stock-data) | [KOGL Tipo 1](https://www.data.go.kr/data/15094808/openapi.do) e [termos da fonte dos CSVs](https://cashlogy.kr/terms), § 4. Citar FSC, KRX e cashlogy.kr |
| Banco Central Europeu | Taxas de referência para o câmbio cruzado KRW/BRL | Diário | Grátis | API EXR | [Termos do BCE](https://www.ecb.europa.eu/services/using-our-site/disclaimer/html/index.en.html). Citar a fonte e indicar cálculos derivados |
| Sparcero | Negócios em Xetra e Stuttgart publicados sob MiFID II | Desde setembro de 2025 nos mercados utilizados | Grátis | Arquivos diários públicos | [MiFID II / MiFIR](https://sparcero.com/mifid-ii-data-licence/), acesso gratuito aos dados publicados, com o crédito Market data by Sparcero |
| B3 COTAHIST | Ações, BDR, FII, ETF, com deslistados | Desde 1986, sem proventos | Download grátis | Arquivos grandes | **Não sem autorização da B3.** Conferido |
| Nasdaq Trader | Listados nos EUA | Só lista atual | Grátis | Arquivo único | Termos não conferidos |
| SEC EDGAR / N-PORT | CIK, SIC, classes; retorno total mensal de fundos e ETFs | N-PORT desde out/2019, trimestral | Grátis | User-Agent com contato; 10 req/s | N-PORT em domínio público (conferido) |
| ESMA FIRDS | Instrumentos em praças da UE | Arquivos semanais | Grátis | XML grande | Aviso legal não conferido |
| HKEX | Ações, REITs, ETPs de Hong Kong | Só lista atual | Grátis | URL não conferida | Termos não conferidos |
| US Treasury (TreasuryDirect, FedInvest) | Títulos e preço por CUSIP | Consultas históricas por data | Grátis | 1 consulta por data | [Termos do TreasuryDirect](https://treasurydirect.gov/legal-information/terms/) limitam a cópia a uso pessoal não comercial. Exibição pública desabilitada |
| Deutsche Bundesbank | Preço limpo de referência em EUR para Bunds, Bobls e Schätze | Planilhas mensais com os dias de negociação | Grátis | Arquivo do Bundesbank | [Seção 4.1 dos termos de uso](https://www.bundesbank.de/en/homepage/user-information/conditions-for-the-general-use-of-the-website-764706). Source: Deutsche Bundesbank |
| EIA | Brent e WTI à vista | Desde 1986/1987 | Grátis | Chave de API | Obra do governo dos EUA, citando |
| Banco Mundial (Pink Sheet) | Ouro, prata | Média mensal desde 1960 | Grátis | Endereço da planilha muda | Sim, CC BY 4.0, citando |
| Coin Metrics Community | BTC, ETH em US$ | BTC desde 2010; ETH desde 2015 | Grátis | Limite de requisições | **Só uso não comercial** (CC BY-NC 4.0). Conferido |
| Bisq Markets | Negócios públicos de BTC/USD | Desde 2016, com liquidez variável | Grátis | API pública destinada a integrações de terceiros | Cálculo próprio sobre os negócios divulgados pela [rede Bisq](https://bisq.community/t/announcing-the-trading-api/3424) |
| Ethereum / Uniswap v3 | Negócios no pool WETH/USDC | Desde 2021 | Grátis | Registros públicos da Ethereum via [RPC público](https://drpc.org/docs/ethereum-api/eventlogs/eth_getLogs) | Cálculo do MeuInvest sobre eventos públicos da Ethereum. Conferência por amostragem no [AWS Public Blockchain Data](https://registry.opendata.aws/aws-public-blockchain/) |
| Tiingo | Preços, dividendos, splits (EUA) | Longo | Pago para redistribuir | Por plano | Planos comuns: só uso próprio. Conferido |
| ANBIMA | IMA, IDA, debêntures | Longo | Contrato | - | **Não**: camada pública só consultar/citar. Conferido |

## Alternativas descartadas

- **Yahoo Finance** (usado pela versão anterior do app): endpoint não oficial; não é a fonte da nova base.
- **Coinbase**: os termos de dados de mercado proíbem redistribuir ou exibir a terceiros.
- **CoinGecko** grátis: 365 dias de histórico; exibição pública exige plano pago.
- **EODHD** pessoal: não permite exibir a terceiros.

## Por categoria

| Categoria | Lista de ativos | Preços / retornos | Prazos possíveis | Situação |
|---|---|---|---|---|
| RF pública BR | Tesouro | Tesouro; índice Selic | 1-20 (título só enquanto existiu) | Gratuita |
| RF privada BR | CVM ofertas | Só índice CDI | CDI: 1-20 | **Sem fonte gratuita de preço** (ANBIMA paga) |
| RF pública int. | Deutsche Bundesbank | Preços limpos de referência em Frankfurt | Conforme o título e o histórico em XLSX | Alemanha. Para os EUA, o FedInvest requer verificação de autorização de exibição |
| RF privada int. | Emissores e bolsas | Medianas mensais de negócios de títulos corporativos em Stuttgart, via Sparcero | 1 ano nas séries verificadas | Preço em percentual do valor nominal, sem adicionar cupons |
| Ações BR | CVM CDA; B3 | Valores unitários conciliados no CDA; B3 para preços diretos | 1, 5 e 10 nas séries atualmente verificadas | CDA aberto. Preço direto da B3 depende de autorização |
| Ações EUA | CVM CDA; Nasdaq Trader; SEC | Valores unitários em reais, conciliados no CDA para os códigos confirmados | 1 e 5 nas séries atualmente verificadas | CDA aberto. Provedores de preços diretos exigem contrato de exibição |
| Ações Europa | Xetra; ESMA (UE/EEE) | Fechamentos de ação na Xetra, via Sparcero | 1 ano nas séries verificadas | Seleção de ações alemãs |
| Ações outros | FSC / KRX | Fechamentos em KRW | 1 e 5 conforme o papel | Seleção de ações sul-coreanas |
| Fundos BR | CVM | CVM (cota) | 1-20 | Gratuita |
| Fundos int. | CVM CDA; SEC (EUA) | Valor unitário em reais para classes de fundos verificadas no CDA; N-PORT complementar | 1 ano nas séries do CDA verificadas | CDA aberto. Arquivo de carga do N-PORT indisponível no ambiente |
| FIIs | CVM | CVM (patrimonial); B3 (mercado) | 1, 5, 10 | 20 anos: CVM começa em 2016 |
| REITs | FSC / KRX | Fechamentos em KRW | 1 e 5 conforme o papel | Seleção de REITs sul-coreanos |
| Moedas (5) | fixa | PTAX | 1-20 | Gratuita |
| Ouro, prata | fixa | Banco Mundial | 1-20 | Gratuita (média mensal). Preço diário LBMA exige licença (não conferido) |
| Petróleo | fixa | EIA | 1-20 | Gratuita |
| Bitcoin, Ethereum | fixa | Negócios da rede Bisq e da Uniswap v3 | Conforme as observações mensais disponíveis | Bitcoin em USD. Ether em USDC, usado como aproximação de USD. Coin Metrics em uso não comercial |
| ETFs BR | CVM CDA; cadastro CVM | Valores unitários conciliados no CDA | 1 e 5 nas séries atualmente verificadas | CDA aberto |
| ETFs EUA | CVM CDA; identificação do emissor | Valores unitários em reais, conciliados no CDA; N-PORT como fonte complementar | 1 e 5 nas séries atualmente verificadas | CDA aberto. Arquivo de carga do N-PORT indisponível no ambiente |
| ETFs Europa | CVM CDA; identificação do emissor | Valores unitários em reais, conciliados no CDA para listagens verificadas | 1 nas séries atualmente verificadas | CDA aberto |
| ETFs int. | CMF Chile; Bolsa de Santiago | Valor patrimonial em CLP publicado pela CMF, com câmbio cruzado do BIS | 1 e 5 conforme a série | CMF e BIS autorizam a exibição com atribuição |

A CMF disponibiliza os valores patrimoniais pela consulta **Valores Cuota** de cada fundo.
A reprodução exige citar a CMF. O BIS autoriza a reutilização de suas estatísticas com
atribuição, sem cobrança adicional ao leitor e sem sugerir endosso.

- [CMF Chile, condições de reprodução](https://www.cmfchile.cl/cmf/principal/La-CMF/Politicas-institucionales/1833%3ADescargo-de-Responsabilidades)
- [BIS, termos de uso das estatísticas](https://data.bis.org/help/legal)

## Caminhos para as ações sem custo de redistribuição

1. O usuário do app informa a própria chave da Tiingo no navegador: os termos admitem software que exige a chave
   de cada usuário, desde que o software não distribua os dados.
2. Contratar licença de exibição (Tiingo, Twelve Data, B3). Preços de terceiros variam; pedir proposta.
