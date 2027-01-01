-- Banco de ativos e rentabilidades (SQLite >= 3.35). Frações: 0.25 = 25%. Datas ISO (AAAA-MM-DD).
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS categorias (
  id    TEXT PRIMARY KEY,              -- mesmos ids usados no front (src/data/catalog.ts)
  nome  TEXT NOT NULL,
  ordem INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS fontes (
  id            TEXT PRIMARY KEY,
  nome          TEXT NOT NULL,
  url           TEXT,
  tipo          TEXT NOT NULL CHECK (tipo IN ('oficial','bolsa','provedor','espelho','manual')),
  cobertura     TEXT,
  historico     TEXT,
  custo         TEXT,
  limites       TEXT,
  licenca       TEXT,
  exibicao      TEXT NOT NULL CHECK (exibicao IN
                ('permitida','com_atribuicao','nao_comercial','exige_contrato','nao_verificada')),
  verificado_em TEXT                    -- NULL = termos não conferidos
);

CREATE TABLE IF NOT EXISTS ativos (
  id                   INTEGER PRIMARY KEY,
  chave                TEXT NOT NULL UNIQUE,   -- chave natural estável (ex.: b3:isin:..., cvm:cnpj:...)
  categoria_id         TEXT REFERENCES categorias(id),  -- NULL = auxiliar (IPCA) ou classificação pendente
  categoria_confirmada INTEGER NOT NULL DEFAULT 0,      -- 1 = reclassificado por fonte autoritativa
  nome                 TEXT NOT NULL,
  tipo                 TEXT NOT NULL,   -- acao adr bdr etf fii reit fundo cef titulo indice moeda commodity cripto inflacao
  moeda                TEXT,            -- ISO 4217 da cotação
  mercado              TEXT,
  emissor              TEXT,
  vencimento           TEXT,
  cupom                REAL,            -- taxa anual (fração)
  e_indice             INTEGER NOT NULL DEFAULT 0,      -- 1 = índice de referência, não investível
  ativo                INTEGER NOT NULL DEFAULT 1,      -- 0 = encerrado/deslistado (nunca é apagado)
  data_inicio          TEXT,
  data_fim             TEXT,
  motivo_inativo       TEXT,
  fonte_lista          TEXT NOT NULL REFERENCES fontes(id),
  visto_em             TEXT NOT NULL,
  atualizado_em        TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_ativos_categoria ON ativos(categoria_id, ativo);

CREATE TABLE IF NOT EXISTS identificadores (
  ativo_id INTEGER NOT NULL REFERENCES ativos(id) ON DELETE CASCADE,
  tipo     TEXT NOT NULL,   -- ticker isin cnpj cik series_id class_id cusip moeda codigo
  valor    TEXT NOT NULL,
  mercado  TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (ativo_id, tipo, valor, mercado)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS ix_identificadores_valor ON identificadores(tipo, valor);

CREATE TABLE IF NOT EXISTS series (
  id          INTEGER PRIMARY KEY,
  ativo_id    INTEGER NOT NULL REFERENCES ativos(id) ON DELETE CASCADE,
  fonte_id    TEXT NOT NULL REFERENCES fontes(id),
  tipo        TEXT NOT NULL CHECK (tipo IN
              ('fechamento','cota','pu','indice','spot','media_mensal','retorno_mensal')),
  moeda       TEXT NOT NULL,
  base        TEXT NOT NULL CHECK (base IN ('preco','total')),  -- total = proventos já embutidos
  perspectiva TEXT NOT NULL CHECK (perspectiva IN ('mercado','patrimonial')),
  prioridade  INTEGER NOT NULL DEFAULT 100,    -- menor = preferida
  UNIQUE (ativo_id, fonte_id, tipo)
);

CREATE TABLE IF NOT EXISTS cotacoes (
  serie_id INTEGER NOT NULL REFERENCES series(id) ON DELETE CASCADE,
  data     TEXT NOT NULL,
  valor    REAL NOT NULL,   -- preço, cota, índice ou retorno mensal (fração), conforme series.tipo
  PRIMARY KEY (serie_id, data)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS proventos (
  id             INTEGER PRIMARY KEY,
  ativo_id       INTEGER NOT NULL REFERENCES ativos(id) ON DELETE CASCADE,
  fonte_id       TEXT NOT NULL REFERENCES fontes(id),
  data_ex        TEXT NOT NULL,
  tipo           TEXT NOT NULL CHECK (tipo IN ('dividendo','jcp','rendimento','cupom',
                 'amortizacao','desdobramento','grupamento','bonificacao')),
  valor          REAL,   -- dinheiro por unidade detida na véspera, na moeda do ativo (bruto)
  fator          REAL,   -- unidades novas por antiga: desdobra 1→2 = 2; grupa 10→1 = 0.1
  data_pagamento TEXT,
  CHECK ((valor IS NULL) <> (fator IS NULL)),
  CHECK (fator IS NULL OR fator > 0)
);
CREATE INDEX IF NOT EXISTS ix_proventos ON proventos(ativo_id, data_ex);

-- Intervalo em que a lista de proventos de uma fonte é completa (condição para chamar o retorno de "total").
CREATE TABLE IF NOT EXISTS cobertura_proventos (
  ativo_id INTEGER NOT NULL REFERENCES ativos(id) ON DELETE CASCADE,
  fonte_id TEXT NOT NULL REFERENCES fontes(id),
  desde    TEXT NOT NULL,
  ate      TEXT NOT NULL,
  PRIMARY KEY (ativo_id, fonte_id)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS rentabilidades (
  ativo_id     INTEGER NOT NULL REFERENCES ativos(id) ON DELETE CASCADE,
  data_base    TEXT NOT NULL,
  prazo_anos   INTEGER NOT NULL CHECK (prazo_anos IN (1,5,10,20)),
  moeda        TEXT NOT NULL,      -- 'BRL' ou a moeda original
  medida       TEXT NOT NULL CHECK (medida IN ('nominal','real_ipca')),
  perspectiva  TEXT NOT NULL CHECK (perspectiva IN ('mercado','patrimonial')),
  acumulada    REAL,
  anualizada   REAL,
  tipo_retorno TEXT CHECK (tipo_retorno IN ('total','preco')),
  data_inicial TEXT,
  data_final   TEXT,
  fonte_id     TEXT REFERENCES fontes(id),
  observacao   TEXT,
  motivo_vazio TEXT,
  calculado_em TEXT NOT NULL,
  PRIMARY KEY (ativo_id, data_base, prazo_anos, moeda, medida, perspectiva),
  CHECK ((acumulada IS NULL) = (motivo_vazio IS NOT NULL))
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS execucoes (
  id           INTEGER PRIMARY KEY,
  conector     TEXT NOT NULL,
  parametros   TEXT,
  iniciado_em  TEXT NOT NULL,
  terminado_em TEXT,
  status       TEXT NOT NULL DEFAULT 'em_andamento' CHECK (status IN ('em_andamento','ok','erro')),
  ativos       INTEGER NOT NULL DEFAULT 0,
  cotacoes     INTEGER NOT NULL DEFAULT 0,
  proventos    INTEGER NOT NULL DEFAULT 0,
  ignorados    INTEGER NOT NULL DEFAULT 0,
  erro         TEXT
);

CREATE TABLE IF NOT EXISTS anomalias (
  ativo_id INTEGER NOT NULL REFERENCES ativos(id) ON DELETE CASCADE,
  data     TEXT NOT NULL,
  tipo     TEXT NOT NULL CHECK (tipo IN ('salto','lacuna','nao_positivo','desatualizada','identificador_duplicado')),
  detalhe  TEXT,
  PRIMARY KEY (ativo_id, data, tipo)
) WITHOUT ROWID;

CREATE VIEW IF NOT EXISTS v_rentabilidades AS
SELECT a.id AS ativo_id, a.categoria_id, a.chave, a.nome, a.tipo, a.ativo, a.e_indice,
       (SELECT valor FROM identificadores i WHERE i.ativo_id = a.id AND i.tipo = 'ticker' LIMIT 1) AS ticker,
       r.data_base, r.prazo_anos, r.moeda, r.medida, r.perspectiva, r.acumulada, r.anualizada,
       r.tipo_retorno, r.data_inicial, r.data_final, r.fonte_id, r.observacao, r.motivo_vazio
FROM ativos a JOIN rentabilidades r ON r.ativo_id = a.id;
