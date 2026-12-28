# Fontes de dados

## Fonte integrada

### Yahoo Finance

O adaptador consulta o endpoint público de chart do Yahoo Finance. Os tickers cadastrados são identificadores financeiros conhecidos. O adaptador solicita dados mensais, usa preço ajustado quando disponível e registra a origem e a data de atualização.

Condições atuais devem ser verificadas diretamente na documentação e nos termos do Yahoo Finance. A aplicação não presume cobertura, disponibilidade comercial ou licença permanente.

## Limitações

- O endpoint público pode exigir usuário-agent, bloquear CORS ou mudar sem aviso.
- O plano gratuito não é tratado como garantia de SLA.
- Não há credencial privada no frontend.
- O usuário recebe erro explícito quando uma consulta falha.
- Nenhum dado fictício é apresentado como resultado real.

## Fontes candidatas futuras

- B3 e CVM para dados oficiais brasileiros.
- Banco Central do Brasil e Tesouro Direto.
- Stooq e Alpha Vantage.
- Fontes oficiais de moedas, commodities, fundos e criptomoedas.

Antes da integração, serão verificadas cobertura, limites, licenciamento, condições comerciais e disponibilidade atual.

## Cobertura atual

- Ações brasileiras, americanas e europeias: catálogo com identificadores conhecidos.
- ETFs brasileiros, americanos e europeus: catálogo com identificadores conhecidos.
- Câmbio, ouro, prata, petróleo e criptomoedas: catálogo com identificadores conhecidos.
- Renda fixa pública e privada: categorias disponíveis, sem ativos fictícios.
- Fundos e REITs: categorias disponíveis, sem ativos confirmados nesta entrega.
