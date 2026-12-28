# Documentação técnica

## Arquitetura

O frontend é uma aplicação React + TypeScript + Vite. O domínio financeiro é separado da interface e dos adaptadores externos.

## Fluxo

1. A interface altera o estado da carteira.
2. `domain` valida identificadores e percentuais.
3. `services` consulta fontes por adaptadores.
4. `finance` calcula desempenho e simulações.
5. `storage` persiste localmente ou no Supabase.
6. `exports` gera CSV, XLSX ou PDF.

## Módulos

- `components`: gráfico, editor, histórico, simulação e autenticação.
- `data`: categorias e ativos com tickers confirmados.
- `domain`: tipos e validação da carteira.
- `finance`: retorno acumulado, anualizado, anual e carteira.
- `services`: Yahoo Finance e seleção automática.
- `storage`: localStorage e Supabase.
- `auth`: cadastro, login, recuperação e sessão.
- `exports`: arquivos de entrega.

## Provedor financeiro

`ProviderAdapter` define uma interface única. O adaptador Yahoo consulta o endpoint público de chart, usa preço ajustado quando disponível e aplica cache em memória por 15 minutos. Falhas são retornadas ao usuário; não há dados fictícios.

## Esquema opcional do Supabase

```sql
create table public.portfolios (
  id uuid primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  name text not null,
  data jsonb not null,
  updated_at timestamptz not null default now()
);

alter table public.portfolios enable row level security;

create policy "Usuários leem suas carteiras"
on public.portfolios for select
using (auth.uid() = user_id);

create policy "Usuários inserem suas carteiras"
on public.portfolios for insert
with check (auth.uid() = user_id);

create policy "Usuários atualizam suas carteiras"
on public.portfolios for update
using (auth.uid() = user_id)
with check (auth.uid() = user_id);

create policy "Usuários excluem suas carteiras"
on public.portfolios for delete
using (auth.uid() = user_id);
```

## Segurança

`VITE_SUPABASE_ANON_KEY` é pública por design e deve ser limitada pelas políticas RLS. `SUPABASE_SERVICE_ROLE_KEY` nunca deve ir para o frontend. A aplicação não contém credenciais.

## Limitações

- O Yahoo Finance pode bloquear CORS ou alterar seu endpoint.
- O frontend não possui backend próprio para proxy de dados.
- Dados de renda fixa pública/privada não foram inventados; categorias permanecem sem ativos confirmados até haver uma fonte adequada.
- Conversão cambial, custos e impostos são explicitamente não presumidos.
