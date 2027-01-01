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
| CVM CDA | Valores unitários de ações e ETFs brasileiros e estrangeiros conciliados entre carteiras declaradas | Arquivos desde 2005, com cobertura variável por ativo | Grátis | ZIP mensal ou anual, exclui posições confidenciais | Sim, citando (ODbL). Conferido |
| B3 COTAHIST | Ações, BDR, FII, ETF, com deslistados | Desde 1986, sem proventos | Download grátis | Arquivos grandes | **Não sem autorização da B3.** Conferido |
| Nasdaq Trader | Listados nos EUA | Só lista atual | Grátis | Arquivo único | Termos não conferidos |
| SEC EDGAR / N-PORT | CIK, SIC, classes; retorno total mensal de fundos e ETFs | N-PORT desde out/2019, trimestral | Grátis | User-Agent com contato; 10 req/s | N-PORT em domínio público (conferido) |
| ESMA FIRDS | Instrumentos em praças da UE | Arquivos semanais | Grátis | XML grande | Aviso legal não conferido |
| HKEX | Ações, REITs, ETPs de Hong Kong | Só lista atual | Grátis | URL não conferida | Termos não conferidos |
| US Treasury (TreasuryDirect, FedInvest) | Títulos e preço por CUSIP | Profundidade do FedInvest não conferida | Grátis | 1 consulta por data | Obra do governo dos EUA; termos do site não conferidos |
| EIA | Brent e WTI à vista | Desde 1986/1987 | Grátis | Chave de API | Obra do governo dos EUA, citando |
| Banco Mundial (Pink Sheet) | Ouro, prata | Média mensal desde 1960 | Grátis | Endereço da planilha muda | Sim, CC BY 4.0, citando |
| Coin Metrics Community | BTC, ETH em US$ | BTC desde 2010; ETH desde 2015 | Grátis | Limite de requisições | **Só uso não comercial** (CC BY-NC 4.0). Conferido |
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
| RF pública int. | TreasuryDirect (só EUA) | FedInvest | Conforme o título | Outros países pendentes |
| RF privada int. | - | - | - | **Sem fonte gratuita licenciada.** Pagas: ICE, Bloomberg, LSEG, FINRA TRACE (não conferidas) |
| Ações BR | CVM CDA; B3 | Valores unitários conciliados no CDA; B3 para preços diretos | 1, 5 e 10 nas séries atualmente verificadas | CDA aberto. Preço direto da B3 depende de autorização |
| Ações EUA | CVM CDA; Nasdaq Trader; SEC | Valores unitários em reais, conciliados no CDA para os códigos confirmados | 1 e 5 nas séries atualmente verificadas | CDA aberto. Provedores de preços diretos exigem contrato de exibição |
| Ações Europa | ESMA (UE/EEE) | Provedor pago | - | Reino Unido (FCA) e Suíça (SIX) pendentes |
| Ações outros | HKEX; ESMA; BDRs da B3 | Provedor pago | - | Japão, Índia, Canadá, Austrália pendentes |
| Fundos BR | CVM | CVM (cota) | 1-20 | Gratuita |
| Fundos int. | SEC (EUA) | N-PORT | 1 e 5 | UCITS sem fonte gratuita |
| FIIs | CVM | CVM (patrimonial); B3 (mercado) | 1, 5, 10 | 20 anos: CVM começa em 2016 |
| REITs | SEC (SIC 6798); HKEX | Provedor pago | - | Preço exige licença |
| Moedas (5) | fixa | PTAX | 1-20 | Gratuita |
| Ouro, prata | fixa | Banco Mundial | 1-20 | Gratuita (média mensal). Preço diário LBMA exige licença (não conferido) |
| Petróleo | fixa | EIA | 1-20 | Gratuita |
| Bitcoin, Ethereum | fixa | Coin Metrics | 1, 5, 10 | Só não comercial; não existiam há 20 anos |
| ETFs BR | CVM CDA; cadastro CVM | Valores unitários conciliados no CDA | 1 e 5 nas séries atualmente verificadas | CDA aberto |
| ETFs EUA | CVM CDA; identificação do emissor | Valores unitários em reais, conciliados no CDA; N-PORT como fonte complementar | 1 e 5 nas séries atualmente verificadas | CDA aberto. Arquivo de carga do N-PORT indisponível no ambiente |
| ETFs Europa | CVM CDA; identificação do emissor | Valores unitários em reais, conciliados no CDA para listagens verificadas | 1 nas séries atualmente verificadas | CDA aberto |
| ETFs int. | HKEX; ESMA | Provedor pago | - | Preço exige licença |

## Caminhos para as ações sem custo de redistribuição

1. O usuário do app informa a própria chave da Tiingo no navegador: os termos admitem software que exige a chave
   de cada usuário, desde que o software não distribua os dados.
2. Contratar licença de exibição (Tiingo, Twelve Data, B3). Preços de terceiros variam; pedir proposta.
