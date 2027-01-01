# MeuInvest

Plataforma web para construir, visualizar, analisar e gerenciar carteiras de investimentos.

## Funcionalidades

- Gráfico de pizza completo, responsivo e clicável.
- Adição, edição e exclusão de fatias.
- Categorias amplas e ativos com identificadores financeiros confirmados.
- Seleção manual com histórico individual para períodos de 1, 5, 10 ou 20 anos.
- Seleção automática por rentabilidade histórica sem repetir ativos. A seleção usa séries em reais e exclui índices de referência e ativos inativos.
- Cálculo consolidado com e sem rebalanceamento anual.
- Salvamento local no navegador.
- Cadastro, login, recuperação de senha e salvamento opcional no Supabase.
- Exportação CSV, XLSX e PDF.

## Execução local

```bash
npm install
npm run dev
```

Abra o endereço exibido pelo Vite.

## Publicação

O GitHub Actions publica automaticamente a versão de `main` no GitHub Pages:
<https://luccascaranello-sys.github.io/MeuInvest/>.

Na primeira publicação, habilite **Settings → Pages → Build and deployment →
Source: GitHub Actions**. Depois disso, cada atualização em `main` executa
testes, lint e build antes de publicar. A configuração do Supabase continua
opcional e deve ser feita separadamente para habilitar contas e sincronização
na nuvem.

## Configuração opcional da nuvem

Copie `.env.example` para `.env.local` e configure:

```env
VITE_SUPABASE_URL=https://seu-projeto.supabase.co
VITE_SUPABASE_ANON_KEY=sua-chave-publica
```

Não coloque `SUPABASE_SERVICE_ROLE_KEY` no frontend.

## Validação

```bash
npm run test
npm run lint
npm run build
npm audit
```

## Estrutura

- `src/components`: interface e componentes visuais.
- `src/data`: catálogo de categorias e ativos.
- `src/domain`: entidades e validações.
- `src/finance`: retornos e simulações.
- `src/services`: provedores e seleção automática.
- `src/storage`: persistência local e nuvem.
- `src/auth`: autenticação Supabase.
- `src/exports`: CSV, XLSX e PDF.

## Banco de ativos

O site carrega o catálogo e as séries mensais da exportação estática em `public/dados`.
O [relatório de cobertura](public/dados/COBERTURA.md) enumera os ativos e prazos por categoria.
O [mapa de fontes](banco-dados/docs/FONTES.md) registra origens, termos de uso e lacunas.
Os relatórios e gráficos identificam a data-base, a fonte e o tipo de retorno. O cálculo
em reais usa a cotação do período. Quando houver IPCA para as datas de referência, a
consulta individual também mostra o retorno real. Os índices Selic e CDI são referências.

O [banco SQLite e as instruções de carga](banco-dados/README.md) ficam em `banco-dados`.
O workflow de publicação atualiza as fontes todo dia 20 de cada mês. Também pode ser
executado manualmente com a opção **Atualizar o banco a partir das fontes antes de publicar**.
Os segredos opcionais `EIA_API_KEY` e `SEC_USER_AGENT` habilitam os conectores oficiais
correspondentes. A publicação usa JSON com fontes autorizadas e mantém o SQLite no cache do workflow.

Custos e impostos do investidor ficam fora dos cálculos. A disponibilidade de cada título,
fundo e histórico depende das fontes documentadas. As contas e a sincronização dependem
da configuração opcional do Supabase.
