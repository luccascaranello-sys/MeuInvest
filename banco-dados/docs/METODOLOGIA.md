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
- **Cripto**: fechamento diário em US$ (UTC); sem staking nem forks.
- **Renda fixa**: título individual (Tesouro, Treasury) só tem retorno se existiu na janela inteira e não venceu.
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
- FedInvest: o preço é tratado como limpo (premissa a conferir).
