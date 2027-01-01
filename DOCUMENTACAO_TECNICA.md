# Documentação técnica

## Arquitetura

O frontend é uma aplicação React + TypeScript + Vite. O domínio financeiro é separado da interface e dos adaptadores externos.

## Fluxo

1. A interface altera o estado da carteira.
2. `domain` valida identificadores e percentuais.
3. `services` carrega o catálogo, as rentabilidades e as séries mensais publicadas pelo banco.
4. `finance` calcula desempenho e simulações.
5. `storage` persiste localmente ou no Supabase.
6. `exports` gera CSV, XLSX ou PDF.

## Módulos

- `components`: gráfico, editor, histórico, simulação e autenticação.
- `data`: categorias e identificadores das carteiras anteriores.
- `domain`: tipos e validação da carteira.
- `finance`: retorno acumulado, anualizado, anual e carteira.
- `services`: leitura da exportação pública e seleção automática.
- `storage`: localStorage e Supabase.
- `auth`: cadastro, login, recuperação e sessão.
- `exports`: arquivos de entrega.

## Provedor financeiro

`banco-dados` coleta e normaliza as fontes no SQLite. A exportação pública seleciona
fontes autorizadas, organiza os cadastros por categoria e divide as séries em arquivos
carregados sob demanda. O navegador mantém as consultas bem-sucedidas em memória
durante a sessão e permite repetir as que falharem.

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

- A cobertura de séries varia por instrumento, prazo e licença. Veja o [relatório publicado](public/dados/COBERTURA.md).
- Os retornos publicados são brutos de custos e impostos.
