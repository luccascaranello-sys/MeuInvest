# Relatório de cobertura

Data-base: **2026-11-30**. Gerado em 2027-01-02 03:47 UTC.

**Carga provisória:** há números de espelhos no GitHub (fontes `espelho-*`), não das fontes oficiais. Refazer com os conectores oficiais antes de publicar.

As colunas 1, 5, 10 e 20 anos contam ativos com rentabilidade **nominal em reais** preenchida.

| Categoria | Ativos | Inativos | Com série | 1 ano | 5 anos | 10 anos | 20 anos |
|---|---:|---:|---:|---:|---:|---:|---:|
| Renda fixa pública brasileira | 151 | 92 | 151 | 55 | 14 | 7 | 4 |
| Renda fixa privada brasileira | 16754 | 0 | 1 | 1 | 1 | 1 | 1 |
| Renda fixa pública internacional | 5356 | 4812 | 220 | 66 | 32 | 12 | 0 |
| Renda fixa privada internacional | 11 | 0 | 11 | 11 | 0 | 0 | 0 |
| Ações brasileiras | 782 | 0 | 782 | 197 | 154 | 48 | 0 |
| Ações americanas | 5590 | 0 | 6 | 5 | 1 | 0 | 0 |
| Ações europeias | 12 | 0 | 12 | 12 | 0 | 0 | 0 |
| Ações de outros mercados | 8 | 0 | 8 | 8 | 7 | 0 | 0 |
| Fundos brasileiros | 58079 | 26335 | 58079 | 22426 | 12952 | 6029 | 1603 |
| Fundos internacionais | 312 | 0 | 2 | 2 | 0 | 0 | 0 |
| Fundos imobiliários brasileiros | 1789 | 207 | 1787 | 1027 | 395 | 65 | 0 |
| REITs internacionais | 5 | 0 | 5 | 5 | 4 | 0 | 0 |
| Dólar americano | 1 | 0 | 1 | 1 | 1 | 1 | 1 |
| Euro | 1 | 0 | 1 | 1 | 1 | 1 | 1 |
| Libra esterlina | 1 | 0 | 1 | 1 | 1 | 1 | 1 |
| Franco suíço | 1 | 0 | 1 | 1 | 1 | 1 | 1 |
| Iene japonês | 1 | 0 | 1 | 1 | 1 | 1 | 1 |
| Ouro | 1 | 0 | 1 | 1 | 1 | 1 | 1 |
| Prata | 1 | 0 | 1 | 1 | 1 | 1 | 1 |
| Petróleo | 2 | 0 | 2 | 2 | 2 | 2 | 2 |
| Bitcoin | 1 | 0 | 1 | 1 | 1 | 0 | 0 |
| Ethereum | 1 | 0 | 1 | 1 | 1 | 0 | 0 |
| ETFs brasileiros | 210 | 13 | 210 | 64 | 22 | 0 | 0 |
| ETFs americanos | 5836 | 0 | 2 | 1 | 1 | 0 | 0 |
| ETFs europeus | 2 | 0 | 2 | 2 | 0 | 0 | 0 |
| ETFs internacionais | 6 | 0 | 6 | 6 | 3 | 0 | 0 |

## Fontes e pendências por categoria

- **Renda fixa pública brasileira**: fontes bcb-sgs, tesouro. Vazios: ativo encerrado em (data); sem preço na data-base (368 campos); histórico insuficiente: série começa em (data) (156 campos).
- **Renda fixa privada brasileira**: fontes bcb-sgs, cvm. Vazios: sem preço: a ANBIMA exige contrato para formar base de dados (67012 campos).
- **Renda fixa pública internacional**: fontes bundesbank, treasury. Vazios: sem série de preços carregada (20544 campos); ativo encerrado em (data); sem preço na data-base (564 campos).
- **Renda fixa privada internacional**: fontes sparcero. Vazios: histórico insuficiente: série começa em (data) (33 campos).
- **Ações brasileiras**: fontes cvm-cda. Vazios: série termina em (data), antes da data-base (2208 campos); histórico insuficiente: série começa em (data) (331 campos).
- **Ações americanas**: fontes cvm-cda-ext, espelho-nasdaq. Vazios: sem preço: não há fonte gratuita com licença de exibição (ver docs/FONTES.md) (22336 campos); histórico insuficiente: série começa em (data) (12 campos).
- **Ações europeias**: fontes sparcero. Vazios: histórico insuficiente: série começa em (data) (36 campos).
- **Ações de outros mercados**: fontes fsc-krx. Vazios: histórico insuficiente: série começa em (data) (17 campos).
- **Fundos brasileiros**: fontes cvm. Vazios: ativo encerrado em (data); sem preço na data-base (105192 campos); histórico insuficiente: série começa em (data) (58815 campos).
- **Fundos internacionais**: fontes cvm-cda-ext, espelho-nasdaq. Vazios: sem preço: não há fonte gratuita com licença de exibição (ver docs/FONTES.md) (1240 campos); histórico insuficiente: série começa em (data) (6 campos).
- **Fundos imobiliários brasileiros**: fontes cvm. Vazios: faltam N meses de retorno (primeiro: (data)) (5661 campos); sem série de preços carregada (8 campos).
- **REITs internacionais**: fontes fsc-krx. Vazios: histórico insuficiente: série começa em (data) (11 campos).
- **Dólar americano**: fontes bcb-ptax, espelho-h10. Vazios: nenhum campo vazio.
- **Euro**: fontes bcb-ptax, espelho-h10. Vazios: nenhum campo vazio.
- **Libra esterlina**: fontes bcb-ptax, espelho-h10. Vazios: nenhum campo vazio.
- **Franco suíço**: fontes bcb-ptax, espelho-h10. Vazios: nenhum campo vazio.
- **Iene japonês**: fontes bcb-ptax, espelho-h10. Vazios: nenhum campo vazio.
- **Ouro**: fontes espelho-wb, worldbank. Vazios: nenhum campo vazio.
- **Prata**: fontes worldbank. Vazios: nenhum campo vazio.
- **Petróleo**: fontes espelho-eia. Vazios: nenhum campo vazio.
- **Bitcoin**: fontes bisq, espelho-coinmetrics. Vazios: histórico insuficiente: série começa em (data) (2 campos).
- **Ethereum**: fontes espelho-coinmetrics, ethereum-dex. Vazios: histórico insuficiente: série começa em (data) (2 campos).
- **ETFs brasileiros**: fontes cvm, cvm-cda. Vazios: série termina em (data), antes da data-base (484 campos); histórico insuficiente: série começa em (data) (251 campos).
- **ETFs americanos**: fontes cvm-cda-ext, espelho-nasdaq. Vazios: sem preço: não há fonte gratuita com licença de exibição (ver docs/FONTES.md) (23336 campos); série termina em (data), antes da data-base (4 campos).
- **ETFs europeus**: fontes cvm-cda-ext. Vazios: histórico insuficiente: série começa em (data) (6 campos).
- **ETFs internacionais**: fontes cmf-chile. Vazios: histórico insuficiente: série começa em (data) (15 campos).

## Anomalias detectadas

desatualizada: 6332, lacuna: 3328, nao_positivo: 1, salto: 6646

## Última execução de cada conector

| Conector | Status | Ativos | Cotações | Quando (UTC) |
|---|---|---:|---:|---|
| bcb-cambio | ok | 5 | 27610 | 2027-01-01 17:31 |
| bcb-indices | ok | 3 | 13882 | 2027-01-01 17:31 |
| bitcoin-bisq | ok | 1 | 112 | 2027-01-02 03:18 |
| bundesbank | ok | 220 | 12159 | 2027-01-02 03:01 |
| cmf-chile | ok | 6 | 9224 | 2027-01-02 03:46 |
| cvm-cda | ok | 988 | 74984 | 2027-01-01 18:04 |
| cvm-cda-exterior | ok | 12 | 699 | 2027-01-02 02:47 |
| cvm-fii | ok | 1789 | 84840 | 2027-01-01 17:49 |
| cvm-fundos | ok | 58111 | 3915891 | 2027-01-01 17:33 |
| cvm-ofertas | ok | 17314 | 0 | 2027-01-01 17:36 |
| espelhos | ok | 11746 | 69982 | 2026-12-30 01:18 |
| ethereum-dex | ok | 1 | 66 | 2027-01-02 03:26 |
| krx | ok | 13 | 21449 | 2027-01-02 03:16 |
| sparcero | ok | 23 | 299 | 2027-01-02 03:34 |
| tesouro | ok | 150 | 180305 | 2027-01-01 17:49 |
| treasury-lista | ok | 5136 | 0 | 2027-01-01 17:40 |
| worldbank | ok | 2 | 1606 | 2027-01-01 17:33 |
