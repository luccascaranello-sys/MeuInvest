# MeuInvest

Plataforma web para construir, visualizar, analisar e gerenciar carteiras de investimentos.

## Funcionalidades

- Gráfico de pizza completo, responsivo e clicável.
- Adição, edição e exclusão de fatias.
- Categorias amplas e ativos com identificadores financeiros confirmados.
- Seleção manual com histórico individual para períodos de 1, 5, 10 ou 20 anos.
- Seleção automática por rentabilidade histórica sem repetir ativos.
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

## Limitações

- Dados históricos são consultados em tempo real no Yahoo Finance; a disponibilidade depende da rede, CORS e regras da origem.
- Categorias sem ativos confirmados permanecem disponíveis, mas não podem receber seleção automática.
- Custos, impostos, distribuições e conversão cambial não são presumidos.
- O Supabase somente funciona após configurar o projeto e aplicar o esquema documentado.
