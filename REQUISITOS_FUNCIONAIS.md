# Requisitos funcionais

## Implementado

- Gráfico de pizza completo com fatias clicáveis.
- Adição, edição e exclusão de fatias.
- Percentuais validados e soma de 100%.
- Categorias repetidas.
- Seleção manual de ativos.
- Histórico individual com 1, 5, 10 e 20 anos.
- Seleção automática por rentabilidade comparável.
- Ausência de duplicidade na seleção automática.
- Preservação dos percentuais.
- Cálculo consolidado com e sem rebalanceamento anual.
- Salvamento local.
- Cadastro, login e recuperação de senha opcional.
- Salvamento, listagem, abertura, duplicação e exclusão na nuvem.
- Exportação CSV, XLSX e PDF.
- Interface responsiva.

## Dados e segurança

- Não inventar identificadores financeiros.
- Não apresentar dados fictícios como reais.
- Registrar origem e data de atualização.
- Não armazenar credenciais privadas no frontend.
- Aplicar RLS no Supabase.
- Informar limitações e dados não disponíveis.

## Pendências

- Cobertura completa de renda fixa, fundos e REITs depende de fontes adequadas.
- Custos, impostos e distribuições não estão disponíveis em todas as fontes.
- O frontend depende de CORS para consultas diretas ao Yahoo Finance.
- Testes de navegador e integração real do Supabase permanecem condicionados a credenciais e ambiente.
